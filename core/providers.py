import uuid
from django.conf import settings
from django.utils import timezone


class MockFileProvider:
    """Mock 文件提供器 - 用于模拟合同附件上传和下载"""
    
    MOCK_FILE_TYPES = {
        'pdf': 'application/pdf',
        'doc': 'application/msword',
        'docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        'jpg': 'image/jpeg',
        'jpeg': 'image/jpeg',
        'png': 'image/png',
    }
    
    @classmethod
    def generate_mock_url(cls, filename=None, file_type='pdf'):
        """
        生成 Mock 文件 URL
        
        Args:
            filename: 原始文件名（可选）
            file_type: 文件类型（pdf, doc, docx, jpg, jpeg, png）
        
        Returns:
            str: Mock 文件 URL
        """
        file_id = str(uuid.uuid4())
        timestamp = int(timezone.now().timestamp())
        
        if filename:
            # 从原始文件名提取扩展名
            ext = filename.split('.')[-1].lower() if '.' in filename else file_type
        else:
            ext = file_type
        
        # 生成 Mock URL
        mock_url = f"{settings.MOCK_FILE_BASE_URL}{file_id}_{timestamp}.{ext}"
        
        return mock_url
    
    @classmethod
    def upload_mock_file(cls, filename=None, file_type='pdf', metadata=None):
        """
        模拟上传文件
        
        Args:
            filename: 原始文件名
            file_type: 文件类型
            metadata: 元数据字典
        
        Returns:
            dict: 包含 URL 和文件信息的字典
        """
        url = cls.generate_mock_url(filename, file_type)
        
        file_info = {
            'url': url,
            'file_id': url.split('/')[-1],
            'filename': filename or f'mock_file_{int(timezone.now().timestamp())}.{file_type}',
            'file_type': cls.MOCK_FILE_TYPES.get(file_type, 'application/octet-stream'),
            'size': 1024 * 100,  # Mock 大小：100KB
            'uploaded_at': timezone.now().isoformat(),
            'metadata': metadata or {}
        }
        
        return file_info
    
    @classmethod
    def replace_mock_file(cls, old_url, filename=None, file_type='pdf'):
        """
        模拟替换文件
        
        Args:
            old_url: 旧文件 URL
            filename: 新文件名
            file_type: 新文件类型
        
        Returns:
            dict: 包含新 URL 和文件信息的字典
        """
        new_file_info = cls.upload_mock_file(filename, file_type)
        
        # 记录旧文件信息（用于审计）
        new_file_info['old_url'] = old_url
        new_file_info['replaced_at'] = timezone.now().isoformat()
        
        return new_file_info
    
    @classmethod
    def get_mock_file_info(cls, url):
        """
        获取 Mock 文件信息
        
        Args:
            url: 文件 URL
        
        Returns:
            dict: 文件信息
        """
        if not url:
            return None
        
        # 从 URL 中提取信息
        filename = url.split('/')[-1]
        parts = filename.split('_')
        
        if len(parts) >= 2:
            file_id = parts[0]
            timestamp_part = parts[1].split('.')[0] if '.' in parts[1] else parts[1]
            ext = filename.split('.')[-1].lower() if '.' in filename else 'pdf'
            
            try:
                timestamp = int(timestamp_part)
                uploaded_at = timezone.datetime.fromtimestamp(timestamp, tz=timezone.get_current_timezone())
            except (ValueError, OSError):
                uploaded_at = timezone.now()
            
            return {
                'url': url,
                'file_id': file_id,
                'filename': filename,
                'file_type': cls.MOCK_FILE_TYPES.get(ext, 'application/octet-stream'),
                'size': 1024 * 100,
                'uploaded_at': uploaded_at.isoformat(),
                'exists': True
            }
        
        return {
            'url': url,
            'file_id': str(uuid.uuid4()),
            'filename': filename,
            'file_type': 'application/octet-stream',
            'size': 1024 * 100,
            'uploaded_at': timezone.now().isoformat(),
            'exists': False
        }


class MockSMSService:
    """Mock 短信服务"""
    
    @classmethod
    def send_contract_expiry_reminder(cls, phone, employee_name, days_left):
        """
        模拟发送合同到期提醒短信
        
        Args:
            phone: 手机号码
            employee_name: 员工姓名
            days_left: 剩余天数
        
        Returns:
            dict: 发送结果
        """
        message = f"【合同提醒】{employee_name}您好，您的劳动合同将在 {days_left} 天后到期，请及时联系 HR 办理续签手续。"
        
        return {
            'success': True,
            'phone': phone,
            'message': message,
            'message_id': str(uuid.uuid4()),
            'sent_at': timezone.now().isoformat()
        }


class MockEmailService:
    """Mock 邮件服务"""
    
    @classmethod
    def send_contract_expiry_reminder(cls, email, employee_name, days_left, contract_no):
        """
        模拟发送合同到期提醒邮件
        
        Args:
            email: 邮箱地址
            employee_name: 员工姓名
            days_left: 剩余天数
            contract_no: 合同编号
        
        Returns:
            dict: 发送结果
        """
        subject = f"劳动合同到期提醒 - {days_left}天后到期"
        body = f"""
        尊敬的 {employee_name}：

        您好！您的劳动合同（合同编号：{contract_no}）将在 {days_left} 天后到期。

        为了不影响您的正常工作，请及时与人力资源部门联系，办理合同续签手续。

        如有任何疑问，请联系 HR 部门。

        此致
        人力资源部
        """
        
        return {
            'success': True,
            'to': email,
            'subject': subject,
            'body': body,
            'message_id': str(uuid.uuid4()),
            'sent_at': timezone.now().isoformat()
        }


class MockESignService:
    """Mock 电子签约服务"""
    
    @classmethod
    def create_signing_session(cls, contract_id, employee_name, employee_email):
        """
        模拟创建电子签约会话
        
        Args:
            contract_id: 合同 ID
            employee_name: 员工姓名
            employee_email: 员工邮箱
        
        Returns:
            dict: 签约会话信息
        """
        session_id = str(uuid.uuid4())
        signing_url = f"http://localhost:8000/mock/signing/{session_id}"
        
        return {
            'success': True,
            'session_id': session_id,
            'signing_url': signing_url,
            'contract_id': contract_id,
            'employee_name': employee_name,
            'employee_email': employee_email,
            'status': 'pending',
            'created_at': timezone.now().isoformat(),
            'expires_at': (timezone.now() + timezone.timedelta(hours=24)).isoformat()
        }
    
    @classmethod
    def get_signing_status(cls, session_id):
        """
        模拟获取签约状态
        
        Args:
            session_id: 签约会话 ID
        
        Returns:
            dict: 签约状态
        """
        # Mock 状态：随机返回 pending 或 signed
        import random
        status = random.choice(['pending', 'signed', 'expired'])
        
        result = {
            'success': True,
            'session_id': session_id,
            'status': status,
            'checked_at': timezone.now().isoformat()
        }
        
        if status == 'signed':
            result['signed_at'] = (timezone.now() - timezone.timedelta(hours=1)).isoformat()
            result['signed_by'] = 'Mock Signer'
        
        return result
