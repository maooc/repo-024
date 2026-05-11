from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import authenticate
from django.utils import timezone
from django.db import transaction
from django.shortcuts import get_object_or_404

from core.models import User, Employee, Contract, ContractVersion, RenewalTask, AuditLog
from core.serializers import (
    UserSerializer, EmployeeSerializer, EmployeeListSerializer,
    ContractSerializer, ContractListSerializer, ContractCreateSerializer,
    ContractVersionSerializer, RenewalTaskSerializer, RenewalTaskListSerializer,
    CompleteRenewalSerializer, AuditLogSerializer, AuditLogListSerializer,
    EmployeeContractSummarySerializer, UploadAttachmentSerializer,
    ReplaceAttachmentSerializer, LoginSerializer
)
from core.permissions import (
    IsContractHR, CanManageContracts, CanViewOwnContract,
    CanViewAuditLogs, CanAccessAttachment, CanManageRenewalTasks,
    CanViewEmployees, CanTriggerScan, CanViewContractVersions
)
from core.services import ContractService, RenewalScannerService, AuditLogService
from core.providers import MockFileProvider


class LoginViewSet(viewsets.ViewSet):
    """登录视图集"""
    
    permission_classes = [permissions.AllowAny]
    
    @action(detail=False, methods=['post'])
    def login(self, request):
        """用户登录"""
        serializer = LoginSerializer(data=request.data)
        if not serializer.is_valid():
            return Response({
                'success': False,
                'message': '参数验证失败',
                'errors': serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)
        
        username = serializer.validated_data['username']
        password = serializer.validated_data['password']
        
        user = authenticate(request, username=username, password=password)
        
        if user is None:
            AuditLogService.log_action(
                user=None,
                action='login',
                object_type='user',
                object_name=username,
                success=False,
                error_message='用户名或密码错误',
                ip_address=request.META.get('REMOTE_ADDR'),
                user_agent=request.META.get('HTTP_USER_AGENT')
            )
            return Response({
                'success': False,
                'message': '用户名或密码错误'
            }, status=status.HTTP_401_UNAUTHORIZED)
        
        if not user.is_active:
            AuditLogService.log_action(
                user=user,
                action='login',
                object_type='user',
                object_name=username,
                success=False,
                error_message='用户已被禁用',
                ip_address=request.META.get('REMOTE_ADDR'),
                user_agent=request.META.get('HTTP_USER_AGENT')
            )
            return Response({
                'success': False,
                'message': '用户已被禁用'
            }, status=status.HTTP_403_FORBIDDEN)
        
        refresh = RefreshToken.for_user(user)
        
        AuditLogService.log_login(
            user=user,
            ip_address=request.META.get('REMOTE_ADDR'),
            user_agent=request.META.get('HTTP_USER_AGENT')
        )
        
        user_data = UserSerializer(user).data
        
        return Response({
            'success': True,
            'message': '登录成功',
            'data': {
                'access': str(refresh.access_token),
                'refresh': str(refresh),
                'user': user_data
            }
        })
    
    @action(detail=False, methods=['post'])
    def logout(self, request):
        """用户登出"""
        if request.user.is_authenticated:
            AuditLogService.log_action(
                user=request.user,
                action='logout',
                object_type='user',
                object_name=request.user.username,
                success=True,
                ip_address=request.META.get('REMOTE_ADDR'),
                user_agent=request.META.get('HTTP_USER_AGENT')
            )
        
        return Response({
            'success': True,
            'message': '登出成功'
        })


class EmployeeViewSet(viewsets.ReadOnlyModelViewSet):
    """员工视图集"""
    
    queryset = Employee.objects.all()
    serializer_class = EmployeeSerializer
    
    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            return [CanViewEmployees()]
        return [IsContractHR()]
    
    def get_serializer_class(self):
        if self.action == 'list':
            return EmployeeListSerializer
        return EmployeeSerializer
    
    def get_queryset(self):
        queryset = Employee.objects.all()
        
        # 支持按工号、姓名、部门筛选
        employee_id = self.request.query_params.get('employee_id')
        name = self.request.query_params.get('name')
        department = self.request.query_params.get('department')
        is_active = self.request.query_params.get('is_active')
        
        if employee_id:
            queryset = queryset.filter(employee_id__icontains=employee_id)
        if name:
            queryset = queryset.filter(name__icontains=name)
        if department:
            queryset = queryset.filter(department__icontains=department)
        if is_active is not None:
            queryset = queryset.filter(is_active=is_active.lower() == 'true')
        
        return queryset.order_by('-created_at')


class ContractViewSet(viewsets.ModelViewSet):
    """合同视图集"""
    
    queryset = Contract.objects.all()
    serializer_class = ContractSerializer
    
    def get_permissions(self):
        if self.action == 'create':
            return [IsContractHR()]
        return [CanManageContracts()]
    
    def get_serializer_class(self):
        if self.action == 'list':
            return ContractListSerializer
        elif self.action == 'create':
            return ContractCreateSerializer
        return ContractSerializer
    
    def get_queryset(self):
        queryset = Contract.objects.all()
        
        # 支持筛选
        employee_id = self.request.query_params.get('employee_id')
        contract_no = self.request.query_params.get('contract_no')
        contract_type = self.request.query_params.get('contract_type')
        status = self.request.query_params.get('status')
        is_expiring = self.request.query_params.get('is_expiring')
        
        if employee_id:
            queryset = queryset.filter(employee__employee_id__icontains=employee_id)
        if contract_no:
            queryset = queryset.filter(contract_no__icontains=contract_no)
        if contract_type:
            queryset = queryset.filter(contract_type=contract_type)
        if status:
            queryset = queryset.filter(status=status)
        if is_expiring == 'true':
            today = timezone.localdate()
            from django.conf import settings
            end_reminder_date = today + timezone.timedelta(days=settings.CONTRACT_EXPIRY_REMINDER_DAYS)
            queryset = queryset.filter(
                status='active',
                end_date__range=(today, end_reminder_date)
            )
        
        return queryset.order_by('-created_at')
    
    def create(self, request, *args, **kwargs):
        """创建合同"""
        serializer = self.get_serializer(data=request.data)
        if not serializer.is_valid():
            return Response({
                'success': False,
                'message': '参数验证失败',
                'errors': serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)
        
        with transaction.atomic():
            contract = serializer.save(
                created_by=request.user,
                status='active'
            )
            
            # 创建初始版本
            ContractService.create_contract_version(
                contract=contract,
                change_type='create',
                change_reason='合同创建',
                created_by=request.user
            )
            
            # 记录审计日志
            AuditLogService.log_contract_create(
                user=request.user,
                contract=contract,
                ip_address=request.META.get('REMOTE_ADDR')
            )
        
        output_serializer = ContractSerializer(contract)
        return Response({
            'success': True,
            'message': '合同创建成功',
            'data': output_serializer.data
        }, status=status.HTTP_201_CREATED)
    
    def retrieve(self, request, *args, **kwargs):
        """获取合同详情"""
        instance = self.get_object()
        
        # 记录审计日志
        AuditLogService.log_contract_view(
            user=request.user,
            contract=instance,
            ip_address=request.META.get('REMOTE_ADDR')
        )
        
        serializer = self.get_serializer(instance)
        return Response({
            'success': True,
            'data': serializer.data
        })


class RenewalTaskViewSet(viewsets.ReadOnlyModelViewSet):
    """续签待办视图集"""
    
    queryset = RenewalTask.objects.all()
    serializer_class = RenewalTaskSerializer
    
    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            return [CanViewEmployees()]
        return [CanManageRenewalTasks()]
    
    def get_serializer_class(self):
        if self.action == 'list':
            return RenewalTaskListSerializer
        return RenewalTaskSerializer
    
    def get_queryset(self):
        queryset = RenewalTask.objects.all()
        
        # 支持筛选
        status = self.request.query_params.get('status')
        contract_no = self.request.query_params.get('contract_no')
        
        if status:
            queryset = queryset.filter(status=status)
        if contract_no:
            queryset = queryset.filter(contract__contract_no__icontains=contract_no)
        
        return queryset.order_by('-created_at')
    
    @action(detail=True, methods=['post'], permission_classes=[CanManageRenewalTasks])
    def complete_renewal(self, request, pk=None):
        """完成续签"""
        renewal_task = self.get_object()
        contract = renewal_task.contract
        
        if renewal_task.status == 'completed':
            return Response({
                'success': False,
                'message': '该续签待办已完成'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        if renewal_task.status == 'cancelled':
            return Response({
                'success': False,
                'message': '该续签待办已取消'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        serializer = CompleteRenewalSerializer(data=request.data)
        if not serializer.is_valid():
            return Response({
                'success': False,
                'message': '参数验证失败',
                'errors': serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)
        
        with transaction.atomic():
            # 完成续签
            updated_contract, updated_task, new_version = ContractService.complete_renewal(
                contract=contract,
                renewal_task=renewal_task,
                new_start_date=serializer.validated_data['new_start_date'],
                new_end_date=serializer.validated_data['new_end_date'],
                new_contract_type=serializer.validated_data.get('new_contract_type'),
                new_attachment_url=serializer.validated_data.get('new_attachment_url'),
                new_company_name=serializer.validated_data.get('new_company_name'),
                remarks=serializer.validated_data.get('remarks'),
                completed_by=request.user
            )
            
            # 记录审计日志
            AuditLogService.log_contract_renewal(
                user=request.user,
                contract=updated_contract,
                ip_address=request.META.get('REMOTE_ADDR')
            )
        
        return Response({
            'success': True,
            'message': '续签完成',
            'data': {
                'contract': ContractSerializer(updated_contract).data,
                'renewal_task': RenewalTaskSerializer(updated_task).data,
                'new_version': ContractVersionSerializer(new_version).data
            }
        })


class ContractVersionViewSet(viewsets.ReadOnlyModelViewSet):
    """合同版本视图集"""
    
    queryset = ContractVersion.objects.all()
    serializer_class = ContractVersionSerializer
    permission_classes = [CanViewContractVersions]
    
    def get_queryset(self):
        queryset = ContractVersion.objects.all()
        
        # 支持按合同ID筛选
        contract_id = self.request.query_params.get('contract_id')
        
        if contract_id:
            queryset = queryset.filter(contract_id=contract_id)
        
        return queryset.order_by('-created_at')


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    """审计日志视图集"""
    
    queryset = AuditLog.objects.all()
    serializer_class = AuditLogSerializer
    permission_classes = [CanViewAuditLogs]
    
    def get_serializer_class(self):
        if self.action == 'list':
            return AuditLogListSerializer
        return AuditLogSerializer
    
    def get_queryset(self):
        queryset = AuditLog.objects.all()
        
        # 支持筛选
        action = self.request.query_params.get('action')
        user_id = self.request.query_params.get('user_id')
        object_type = self.request.query_params.get('object_type')
        success = self.request.query_params.get('success')
        start_date = self.request.query_params.get('start_date')
        end_date = self.request.query_params.get('end_date')
        
        if action:
            queryset = queryset.filter(action=action)
        if user_id:
            queryset = queryset.filter(user_id=user_id)
        if object_type:
            queryset = queryset.filter(object_type=object_type)
        if success is not None:
            queryset = queryset.filter(success=success.lower() == 'true')
        if start_date:
            queryset = queryset.filter(created_at__date__gte=start_date)
        if end_date:
            queryset = queryset.filter(created_at__date__lte=end_date)
        
        return queryset.order_by('-created_at')


class EmployeeContractViewSet(viewsets.ViewSet):
    """员工自己的合同视图集"""
    
    permission_classes = [CanViewOwnContract]
    
    def list(self, request):
        """获取自己的合同列表（摘要）"""
        if not hasattr(request.user, 'employee_profile'):
            return Response({
                'success': False,
                'message': '您不是员工用户'
            }, status=status.HTTP_403_FORBIDDEN)
        
        employee = request.user.employee_profile
        contracts = Contract.objects.filter(employee=employee).order_by('-created_at')
        
        serializer = EmployeeContractSummarySerializer(contracts, many=True)
        
        return Response({
            'success': True,
            'data': serializer.data
        })
    
    def retrieve(self, request, pk=None):
        """获取自己的合同详情（摘要）"""
        if not hasattr(request.user, 'employee_profile'):
            return Response({
                'success': False,
                'message': '您不是员工用户'
            }, status=status.HTTP_403_FORBIDDEN)
        
        employee = request.user.employee_profile
        
        # 确保只能查看自己的合同
        contract = get_object_or_404(Contract, pk=pk, employee=employee)
        
        serializer = EmployeeContractSummarySerializer(contract)
        
        return Response({
            'success': True,
            'data': serializer.data
        })


class MockFileViewSet(viewsets.ViewSet):
    """Mock 文件视图集"""
    
    permission_classes = [CanAccessAttachment]
    
    @action(detail=False, methods=['post'])
    def upload(self, request):
        """模拟上传附件"""
        serializer = UploadAttachmentSerializer(data=request.data)
        if not serializer.is_valid():
            return Response({
                'success': False,
                'message': '参数验证失败',
                'errors': serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)
        
        file_info = MockFileProvider.upload_mock_file(
            filename=serializer.validated_data['filename'],
            file_type=serializer.validated_data['file_type']
        )
        
        # 记录审计日志
        AuditLogService.log_action(
            user=request.user,
            action='upload',
            object_type='attachment',
            object_name=file_info['filename'],
            details=f"上传模拟文件：{file_info['filename']}",
            ip_address=request.META.get('REMOTE_ADDR')
        )
        
        return Response({
            'success': True,
            'message': '文件上传成功（Mock）',
            'data': file_info
        })
    
    @action(detail=False, methods=['post'])
    def replace(self, request):
        """模拟替换附件"""
        serializer = ReplaceAttachmentSerializer(data=request.data)
        if not serializer.is_valid():
            return Response({
                'success': False,
                'message': '参数验证失败',
                'errors': serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)
        
        contract_id = serializer.validated_data['contract_id']
        contract = get_object_or_404(Contract, pk=contract_id)
        
        # 获取旧 URL
        old_url = contract.attachment_url
        
        # 模拟上传新文件
        new_file_info = MockFileProvider.replace_mock_file(
            old_url=old_url,
            filename=serializer.validated_data['filename'],
            file_type=serializer.validated_data['file_type']
        )
        
        # 更新合同并创建新版本
        updated_contract, new_version = ContractService.replace_attachment(
            contract=contract,
            new_attachment_url=new_file_info['url'],
            change_reason=f"替换附件：{serializer.validated_data['filename']}",
            created_by=request.user
        )
        
        # 记录审计日志
        AuditLogService.log_action(
            user=request.user,
            action='upload',
            object_type='attachment',
            object_name=new_file_info['filename'],
            details=f"替换合同附件：合同ID={contract_id}，新版本号={new_version.version_number}",
            ip_address=request.META.get('REMOTE_ADDR')
        )
        
        # 序列化返回数据
        from core.serializers import ContractSerializer, ContractVersionSerializer
        
        return Response({
            'success': True,
            'message': '文件替换成功（Mock）',
            'data': {
                'file_info': new_file_info,
                'contract': ContractSerializer(updated_contract).data,
                'new_version': ContractVersionSerializer(new_version).data
            }
        })
    
    @action(detail=False, methods=['get'])
    def download(self, request):
        """模拟下载附件（仅返回文件信息，员工无法访问）"""
        contract_id = request.query_params.get('contract_id')
        
        if not contract_id:
            return Response({
                'success': False,
                'message': '缺少 contract_id 参数'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        contract = get_object_or_404(Contract, pk=contract_id)
        
        if not contract.attachment_url:
            return Response({
                'success': False,
                'message': '该合同没有附件'
            }, status=status.HTTP_404_NOT_FOUND)
        
        file_info = MockFileProvider.get_mock_file_info(contract.attachment_url)
        
        # 记录审计日志
        AuditLogService.log_attachment_access(
            user=request.user,
            contract=contract,
            ip_address=request.META.get('REMOTE_ADDR')
        )
        
        return Response({
            'success': True,
            'message': '文件下载链接已生成（Mock）',
            'data': file_info
        })


@api_view(['POST'])
@permission_classes([CanTriggerScan])
def trigger_expiry_scan(request):
    """触发到期合同扫描"""
    result = RenewalScannerService.scan_expiring_contracts(
        triggered_by=request.user
    )
    
    return Response({
        'success': True,
        'message': f"扫描完成，共扫描 {result['total_scanned']} 份合同",
        'data': result
    })
