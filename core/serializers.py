from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.utils import timezone
from core.models import Employee, Contract, ContractVersion, RenewalTask, AuditLog

User = get_user_model()


def calculate_days_until_expiry(end_date):
    """
    计算距离到期日期的剩余天数
    
    Args:
        end_date: 到期日期（date 对象或 None）
        
    Returns:
        int: 剩余天数（如果已过期返回 0，如果日期为 None 返回 None）
    """
    if end_date:
        today = timezone.localdate()
        days = (end_date - today).days
        return days if days >= 0 else 0
    return None


def get_employee_name_from_contract(obj):
    """
    从关联的合同中获取员工姓名
    
    Args:
        obj: 包含 contract 关联的对象（如 RenewalTask）
        
    Returns:
        str: 员工姓名（如果不存在返回 None）
    """
    return obj.contract.employee.name if obj.contract and obj.contract.employee else None


class ContractExpiryMixin:
    """
    合同到期相关字段的 Mixin
    
    提供以下计算字段：
    - days_until_expiry: 距离到期的剩余天数
    - is_expiring_soon: 是否即将到期（30天内）
    
    使用此 Mixin 的序列化器需要：
    1. 在 fields 中包含 'days_until_expiry' 和/或 'is_expiring_soon'
    2. 定义对应的 SerializerMethodField
    """
    expiry_date_field = 'end_date'
    
    def get_days_until_expiry(self, obj):
        end_date = getattr(obj, self.expiry_date_field, None)
        return calculate_days_until_expiry(end_date)
    
    def get_is_expiring_soon(self, obj):
        return obj.is_expiring_soon()


class RenewalTaskExpiryMixin:
    """
    续签待办到期相关字段的 Mixin
    
    提供以下计算字段：
    - days_until_expiry: 距离到期的剩余天数
    
    使用此 Mixin 的序列化器需要：
    1. 在 fields 中包含 'days_until_expiry'
    2. 定义对应的 SerializerMethodField
    """
    expiry_date_field = 'expiry_date'
    
    def get_days_until_expiry(self, obj):
        expiry_date = getattr(obj, self.expiry_date_field, None)
        return calculate_days_until_expiry(expiry_date)


class RenewalTaskEmployeeMixin:
    """
    续签待办员工姓名字段的 Mixin
    
    提供以下计算字段：
    - employee_name: 员工姓名（从关联的合同获取）
    
    使用此 Mixin 的序列化器需要：
    1. 在 fields 中包含 'employee_name'
    2. 定义对应的 SerializerMethodField
    """
    
    def get_employee_name(self, obj):
        return get_employee_name_from_contract(obj)


class UserSerializer(serializers.ModelSerializer):
    """用户序列化器"""
    
    role_display = serializers.ReadOnlyField(source='get_role_display')
    
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'role', 'role_display', 'is_active', 'created_at']
        read_only_fields = ['id', 'created_at']


class EmployeeSerializer(serializers.ModelSerializer):
    """员工序列化器"""
    
    gender_display = serializers.ReadOnlyField(source='get_gender_display')
    user_username = serializers.ReadOnlyField(source='user.username')
    
    class Meta:
        model = Employee
        fields = [
            'id', 'user', 'user_username', 'employee_id', 'name', 'gender', 
            'gender_display', 'department', 'position', 'phone', 'email', 
            'entry_date', 'is_active', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class EmployeeListSerializer(serializers.ModelSerializer):
    """员工列表序列化器（简化版）"""
    
    gender_display = serializers.ReadOnlyField(source='get_gender_display')
    
    class Meta:
        model = Employee
        fields = [
            'id', 'employee_id', 'name', 'gender', 'gender_display',
            'department', 'position', 'is_active'
        ]


class ContractSerializer(ContractExpiryMixin, serializers.ModelSerializer):
    """合同序列化器"""
    
    contract_type_display = serializers.ReadOnlyField(source='get_contract_type_display')
    status_display = serializers.ReadOnlyField(source='get_status_display')
    employee_name = serializers.ReadOnlyField(source='employee.name')
    employee_id = serializers.ReadOnlyField(source='employee.employee_id')
    is_expiring_soon = serializers.SerializerMethodField()
    days_until_expiry = serializers.SerializerMethodField()
    created_by_username = serializers.ReadOnlyField(source='created_by.username')
    
    class Meta:
        model = Contract
        fields = [
            'id', 'employee', 'employee_name', 'employee_id', 'contract_no',
            'contract_type', 'contract_type_display', 'status', 'status_display',
            'start_date', 'end_date', 'attachment_url', 'company_name', 'remarks',
            'created_by', 'created_by_username', 'is_expiring_soon', 'days_until_expiry',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_by', 'created_at', 'updated_at']


class ContractListSerializer(ContractExpiryMixin, serializers.ModelSerializer):
    """合同列表序列化器（简化版）"""
    
    contract_type_display = serializers.ReadOnlyField(source='get_contract_type_display')
    status_display = serializers.ReadOnlyField(source='get_status_display')
    employee_name = serializers.ReadOnlyField(source='employee.name')
    is_expiring_soon = serializers.SerializerMethodField()
    days_until_expiry = serializers.SerializerMethodField()
    
    class Meta:
        model = Contract
        fields = [
            'id', 'employee_name', 'contract_no', 'contract_type',
            'contract_type_display', 'status', 'status_display',
            'start_date', 'end_date', 'is_expiring_soon', 'days_until_expiry'
        ]


class ContractCreateSerializer(serializers.ModelSerializer):
    """合同创建序列化器"""
    
    class Meta:
        model = Contract
        fields = [
            'employee', 'contract_no', 'contract_type', 'start_date',
            'end_date', 'attachment_url', 'company_name', 'remarks'
        ]
    
    def validate(self, data):
        if data['end_date'] <= data['start_date']:
            raise serializers.ValidationError("结束日期必须晚于开始日期")
        return data


class ContractVersionSerializer(serializers.ModelSerializer):
    """合同版本序列化器"""
    
    change_type_display = serializers.ReadOnlyField(source='get_change_type_display')
    contract_no = serializers.ReadOnlyField(source='contract.contract_no')
    created_by_username = serializers.ReadOnlyField(source='created_by.username')
    
    class Meta:
        model = ContractVersion
        fields = [
            'id', 'contract', 'contract_no', 'version_number', 'change_type',
            'change_type_display', 'change_reason', 'contract_type',
            'start_date', 'end_date', 'attachment_url', 'company_name',
            'remarks', 'created_by', 'created_by_username', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']


class RenewalTaskSerializer(RenewalTaskExpiryMixin, RenewalTaskEmployeeMixin, serializers.ModelSerializer):
    """续签待办序列化器"""
    
    status_display = serializers.ReadOnlyField(source='get_status_display')
    contract_no = serializers.ReadOnlyField(source='contract.contract_no')
    employee_name = serializers.SerializerMethodField()
    assigned_to_username = serializers.ReadOnlyField(source='assigned_to.username')
    completed_by_username = serializers.ReadOnlyField(source='completed_by.username')
    days_until_expiry = serializers.SerializerMethodField()
    
    class Meta:
        model = RenewalTask
        fields = [
            'id', 'contract', 'contract_no', 'employee_name', 'task_no',
            'status', 'status_display', 'expiry_date', 'reminder_days',
            'assigned_to', 'assigned_to_username', 'completed_at',
            'completed_by', 'completed_by_username', 'remarks',
            'days_until_expiry', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'task_no', 'created_at', 'updated_at']


class RenewalTaskListSerializer(RenewalTaskExpiryMixin, RenewalTaskEmployeeMixin, serializers.ModelSerializer):
    """续签待办列表序列化器（简化版）"""
    
    status_display = serializers.ReadOnlyField(source='get_status_display')
    contract_no = serializers.ReadOnlyField(source='contract.contract_no')
    employee_name = serializers.SerializerMethodField()
    days_until_expiry = serializers.SerializerMethodField()
    
    class Meta:
        model = RenewalTask
        fields = [
            'id', 'contract_no', 'employee_name', 'task_no', 'status',
            'status_display', 'expiry_date', 'days_until_expiry', 'created_at'
        ]


class CompleteRenewalSerializer(serializers.Serializer):
    """完成续签序列化器"""
    
    new_start_date = serializers.DateField(required=True)
    new_end_date = serializers.DateField(required=True)
    new_contract_type = serializers.ChoiceField(choices=Contract.CONTRACT_TYPE_CHOICES, required=False)
    new_attachment_url = serializers.URLField(required=False, allow_null=True)
    new_company_name = serializers.CharField(max_length=200, required=False, allow_null=True)
    remarks = serializers.CharField(required=False, allow_null=True)
    
    def validate(self, data):
        if data['new_end_date'] <= data['new_start_date']:
            raise serializers.ValidationError("新结束日期必须晚于新开始日期")
        return data


class AuditLogSerializer(serializers.ModelSerializer):
    """审计日志序列化器"""
    
    action_display = serializers.ReadOnlyField(source='get_action_display')
    username = serializers.ReadOnlyField(source='user.username')
    
    class Meta:
        model = AuditLog
        fields = [
            'id', 'user', 'username', 'action', 'action_display',
            'object_type', 'object_id', 'object_name', 'details',
            'ip_address', 'user_agent', 'success', 'error_message',
            'created_at'
        ]
        read_only_fields = ['id', 'created_at']


class AuditLogListSerializer(serializers.ModelSerializer):
    """审计日志列表序列化器（简化版）"""
    
    action_display = serializers.ReadOnlyField(source='get_action_display')
    username = serializers.ReadOnlyField(source='user.username')
    
    class Meta:
        model = AuditLog
        fields = [
            'id', 'username', 'action', 'action_display',
            'object_type', 'object_name', 'success', 'created_at'
        ]


class EmployeeContractSummarySerializer(ContractExpiryMixin, serializers.ModelSerializer):
    """员工合同摘要序列化器（员工自己查看用）"""
    
    contract_type_display = serializers.ReadOnlyField(source='get_contract_type_display')
    status_display = serializers.ReadOnlyField(source='get_status_display')
    is_expiring_soon = serializers.SerializerMethodField()
    days_until_expiry = serializers.SerializerMethodField()
    
    class Meta:
        model = Contract
        fields = [
            'id', 'contract_no', 'contract_type', 'contract_type_display',
            'status', 'status_display', 'start_date', 'end_date',
            'company_name', 'is_expiring_soon', 'days_until_expiry'
        ]


class UploadAttachmentSerializer(serializers.Serializer):
    """上传附件序列化器"""
    
    filename = serializers.CharField(max_length=200, required=True)
    file_type = serializers.ChoiceField(
        choices=['pdf', 'doc', 'docx', 'jpg', 'jpeg', 'png'],
        default='pdf'
    )


class ReplaceAttachmentSerializer(serializers.Serializer):
    """替换附件序列化器"""
    
    contract_id = serializers.IntegerField(required=True)
    filename = serializers.CharField(max_length=200, required=True)
    file_type = serializers.ChoiceField(
        choices=['pdf', 'doc', 'docx', 'jpg', 'jpeg', 'png'],
        default='pdf'
    )


class LoginSerializer(serializers.Serializer):
    """登录序列化器"""
    
    username = serializers.CharField(required=True)
    password = serializers.CharField(required=True, write_only=True)
