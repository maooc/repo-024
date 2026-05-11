import uuid
from django.utils import timezone
from django.conf import settings
from django.db import transaction
from core.models import Contract, ContractVersion, RenewalTask, AuditLog, User


class ContractService:
    """合同服务类"""
    
    @staticmethod
    def create_contract_version(contract, change_type, change_reason=None, created_by=None):
        """
        创建合同版本
        
        Args:
            contract: 合同对象
            change_type: 变更类型
            change_reason: 变更原因
            created_by: 创建人
        
        Returns:
            ContractVersion: 新创建的版本
        """
        # 获取当前版本号
        version_count = contract.versions.count()
        version_number = str(version_count + 1)
        
        # 创建新版本
        version = ContractVersion.objects.create(
            contract=contract,
            version_number=version_number,
            change_type=change_type,
            change_reason=change_reason,
            contract_type=contract.contract_type,
            start_date=contract.start_date,
            end_date=contract.end_date,
            attachment_url=contract.attachment_url,
            company_name=contract.company_name,
            remarks=contract.remarks,
            created_by=created_by
        )
        
        return version
    
    @staticmethod
    def complete_renewal(contract, renewal_task, new_start_date, new_end_date, 
                         new_contract_type=None, new_attachment_url=None, 
                         new_company_name=None, remarks=None, completed_by=None):
        """
        完成续签
        
        Args:
            contract: 合同对象
            renewal_task: 续签待办对象
            new_start_date: 新开始日期
            new_end_date: 新结束日期
            new_contract_type: 新合同类型（可选）
            new_attachment_url: 新附件URL（可选）
            new_company_name: 新公司名称（可选）
            remarks: 备注
            completed_by: 完成人
        
        Returns:
            tuple: (contract, renewal_task, new_version)
        """
        with transaction.atomic():
            # 创建旧版本（续签前的版本）
            old_version = ContractService.create_contract_version(
                contract=contract,
                change_type='renewal',
                change_reason=remarks or '合同续签',
                created_by=completed_by
            )
            
            # 更新合同信息
            contract.start_date = new_start_date
            contract.end_date = new_end_date
            if new_contract_type:
                contract.contract_type = new_contract_type
            if new_attachment_url:
                contract.attachment_url = new_attachment_url
            if new_company_name:
                contract.company_name = new_company_name
            contract.status = 'active'
            contract.save()
            
            # 更新续签待办
            renewal_task.status = 'completed'
            renewal_task.completed_at = timezone.now()
            renewal_task.completed_by = completed_by
            renewal_task.remarks = remarks
            renewal_task.save()
            
            # 创建新版本（续签后的版本）
            # 前面已经记录了旧版本，这里需要继续递增到下一个版本号。
            new_version_count = contract.versions.count()
            new_version_number = str(new_version_count + 1)
            
            new_version = ContractVersion.objects.create(
                contract=contract,
                version_number=new_version_number,
                change_type='renewal',
                change_reason=remarks or '合同续签（新版本）',
                contract_type=contract.contract_type,
                start_date=contract.start_date,
                end_date=contract.end_date,
                attachment_url=contract.attachment_url,
                company_name=contract.company_name,
                remarks=contract.remarks,
                created_by=completed_by
            )
            
            return contract, renewal_task, new_version
    
    @staticmethod
    def replace_attachment(contract, new_attachment_url, change_reason=None, created_by=None):
        """
        替换合同附件
        
        Args:
            contract: 合同对象
            new_attachment_url: 新附件URL
            change_reason: 变更原因
            created_by: 创建人
        
        Returns:
            tuple: (contract, new_version)
        """
        with transaction.atomic():
            # 创建旧版本
            old_version = ContractService.create_contract_version(
                contract=contract,
                change_type='attachment_replace',
                change_reason=change_reason or '附件替换',
                created_by=created_by
            )
            
            # 更新合同附件
            contract.attachment_url = new_attachment_url
            contract.save()
            
            # 创建新版本
            # 前面已经记录了旧附件版本，这里需要继续递增到下一个版本号。
            new_version_count = contract.versions.count()
            new_version_number = str(new_version_count + 1)
            
            new_version = ContractVersion.objects.create(
                contract=contract,
                version_number=new_version_number,
                change_type='attachment_replace',
                change_reason=change_reason or '附件替换',
                contract_type=contract.contract_type,
                start_date=contract.start_date,
                end_date=contract.end_date,
                attachment_url=contract.attachment_url,
                company_name=contract.company_name,
                remarks=contract.remarks,
                created_by=created_by
            )
            
            return contract, new_version


class RenewalScannerService:
    """续签扫描服务类"""
    
    @staticmethod
    def scan_expiring_contracts(triggered_by=None):
        """
        扫描即将到期的合同并生成续签待办
        
        Args:
            triggered_by: 触发扫描的用户
        
        Returns:
            dict: 扫描结果统计
        """
        today = timezone.localdate()
        reminder_days = settings.CONTRACT_EXPIRY_REMINDER_DAYS
        
        # 计算提醒日期范围
        start_reminder_date = today
        end_reminder_date = today + timezone.timedelta(days=reminder_days)
        
        # 查询即将到期的合同（状态为 active，到期日期在提醒范围内）
        expiring_contracts = Contract.objects.filter(
            status='active',
            end_date__range=(start_reminder_date, end_reminder_date)
        )
        
        created_tasks = []
        existing_tasks = []
        errors = []
        
        for contract in expiring_contracts:
            try:
                # 检查是否已存在待处理的续签待办
                existing_task = RenewalTask.objects.filter(
                    contract=contract,
                    status__in=['pending', 'in_progress']
                ).first()
                
                if existing_task:
                    existing_tasks.append(existing_task)
                    continue
                
                # 创建新的续签待办
                task_no = RenewalScannerService.generate_task_no()
                
                renewal_task = RenewalTask.objects.create(
                    contract=contract,
                    task_no=task_no,
                    status='pending',
                    expiry_date=contract.end_date,
                    reminder_days=reminder_days
                )
                
                created_tasks.append(renewal_task)
                
            except Exception as e:
                errors.append({
                    'contract_id': contract.id,
                    'contract_no': contract.contract_no,
                    'error': str(e)
                })
        
        # 记录审计日志
        if triggered_by:
            AuditLog.objects.create(
                user=triggered_by,
                action='scan',
                object_type='contract',
                object_name='到期合同扫描',
                details=f"扫描结果：新建 {len(created_tasks)} 个待办，已有 {len(existing_tasks)} 个待办，{len(errors)} 个错误"
            )
        
        return {
            'total_scanned': expiring_contracts.count(),
            'created_tasks_count': len(created_tasks),
            'existing_tasks_count': len(existing_tasks),
            'errors_count': len(errors),
            'created_tasks': [t.id for t in created_tasks],
            'errors': errors
        }
    
    @staticmethod
    def generate_task_no():
        """
        生成续签待办编号
        
        Returns:
            str: 待办编号
        """
        timestamp = timezone.now().strftime('%Y%m%d%H%M%S')
        random_str = str(uuid.uuid4())[:6].upper()
        return f"RT-{timestamp}-{random_str}"


class AuditLogService:
    """审计日志服务类"""
    
    @staticmethod
    def log_action(user, action, object_type=None, object_id=None, 
                   object_name=None, details=None, ip_address=None, 
                   user_agent=None, success=True, error_message=None):
        """
        记录审计日志
        
        Args:
            user: 操作用户
            action: 操作类型
            object_type: 对象类型
            object_id: 对象ID
            object_name: 对象名称
            details: 操作详情
            ip_address: IP地址
            user_agent: 用户代理
            success: 是否成功
            error_message: 错误信息
        
        Returns:
            AuditLog: 创建的日志对象
        """
        log = AuditLog.objects.create(
            user=user,
            action=action,
            object_type=object_type,
            object_id=object_id,
            object_name=object_name,
            details=details,
            ip_address=ip_address,
            user_agent=user_agent,
            success=success,
            error_message=error_message
        )
        
        return log
    
    @staticmethod
    def log_login(user, ip_address=None, user_agent=None, success=True):
        """记录登录日志"""
        return AuditLogService.log_action(
            user=user,
            action='login',
            object_type='user',
            object_id=user.id,
            object_name=user.username,
            ip_address=ip_address,
            user_agent=user_agent,
            success=success,
            details='用户登录'
        )
    
    @staticmethod
    def log_contract_view(user, contract, ip_address=None, success=True):
        """记录合同查看日志"""
        return AuditLogService.log_action(
            user=user,
            action='view',
            object_type='contract',
            object_id=contract.id,
            object_name=contract.contract_no,
            ip_address=ip_address,
            success=success,
            details=f"查看合同：{contract.contract_no}"
        )
    
    @staticmethod
    def log_contract_create(user, contract, ip_address=None, success=True):
        """记录合同创建日志"""
        return AuditLogService.log_action(
            user=user,
            action='create',
            object_type='contract',
            object_id=contract.id,
            object_name=contract.contract_no,
            ip_address=ip_address,
            success=success,
            details=f"创建合同：{contract.contract_no}"
        )
    
    @staticmethod
    def log_contract_renewal(user, contract, ip_address=None, success=True):
        """记录合同续签日志"""
        return AuditLogService.log_action(
            user=user,
            action='renewal',
            object_type='contract',
            object_id=contract.id,
            object_name=contract.contract_no,
            ip_address=ip_address,
            success=success,
            details=f"续签合同：{contract.contract_no}"
        )
    
    @staticmethod
    def log_attachment_access(user, contract, ip_address=None, success=True, error_message=None):
        """记录附件访问日志"""
        return AuditLogService.log_action(
            user=user,
            action='download',
            object_type='attachment',
            object_id=contract.id,
            object_name=contract.contract_no,
            ip_address=ip_address,
            success=success,
            error_message=error_message,
            details=f"访问合同附件：{contract.contract_no}"
        )
