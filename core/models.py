from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone
from django.conf import settings


class User(AbstractUser):
    """自定义用户模型"""
    
    ROLE_CHOICES = [
        ('contract_hr', '合同专员'),
        ('legal_viewer', '法务查看'),
        ('employee', '员工'),
        ('auditor', '审计员'),
    ]
    
    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default='employee',
        verbose_name='角色'
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        db_table = 'users'
        verbose_name = '用户'
        verbose_name_plural = '用户'
    
    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"


class Employee(models.Model):
    """员工模型"""
    
    GENDER_CHOICES = [
        ('male', '男'),
        ('female', '女'),
    ]
    
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='employee_profile',
        verbose_name='关联用户'
    )
    employee_id = models.CharField(
        max_length=20,
        unique=True,
        verbose_name='工号'
    )
    name = models.CharField(max_length=50, verbose_name='姓名')
    gender = models.CharField(
        max_length=10,
        choices=GENDER_CHOICES,
        blank=True,
        null=True,
        verbose_name='性别'
    )
    department = models.CharField(max_length=100, blank=True, null=True, verbose_name='部门')
    position = models.CharField(max_length=100, blank=True, null=True, verbose_name='职位')
    phone = models.CharField(max_length=20, blank=True, null=True, verbose_name='电话')
    email = models.EmailField(blank=True, null=True, verbose_name='邮箱')
    entry_date = models.DateField(blank=True, null=True, verbose_name='入职日期')
    is_active = models.BooleanField(default=True, verbose_name='在职状态')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        db_table = 'employees'
        verbose_name = '员工'
        verbose_name_plural = '员工'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.name} ({self.employee_id})"


class Contract(models.Model):
    """合同模型"""
    
    CONTRACT_TYPE_CHOICES = [
        ('labor', '劳动合同'),
        ('internship', '实习协议'),
    ]
    
    STATUS_CHOICES = [
        ('draft', '草稿'),
        ('active', '生效中'),
        ('expired', '已到期'),
        ('terminated', '已终止'),
        ('renewed', '已续签'),
    ]
    
    employee = models.ForeignKey(
        Employee,
        on_delete=models.CASCADE,
        related_name='contracts',
        verbose_name='员工'
    )
    contract_no = models.CharField(
        max_length=50,
        unique=True,
        verbose_name='合同编号'
    )
    contract_type = models.CharField(
        max_length=20,
        choices=CONTRACT_TYPE_CHOICES,
        default='labor',
        verbose_name='合同类型'
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='draft',
        verbose_name='合同状态'
    )
    start_date = models.DateField(verbose_name='开始日期')
    end_date = models.DateField(verbose_name='结束日期')
    attachment_url = models.URLField(
        blank=True,
        null=True,
        verbose_name='附件URL'
    )
    company_name = models.CharField(max_length=200, blank=True, null=True, verbose_name='公司名称')
    remarks = models.TextField(blank=True, null=True, verbose_name='备注')
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_contracts',
        verbose_name='创建人'
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        db_table = 'contracts'
        verbose_name = '合同'
        verbose_name_plural = '合同'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.contract_no} - {self.employee.name}"
    
    def is_expiring_soon(self):
        """判断合同是否即将到期（30天内）"""
        if self.status != 'active':
            return False
        today = timezone.localdate()
        days_until_expiry = (self.end_date - today).days
        return days_until_expiry <= settings.CONTRACT_EXPIRY_REMINDER_DAYS and days_until_expiry >= 0


class ContractVersion(models.Model):
    """合同版本模型"""
    
    CHANGE_TYPE_CHOICES = [
        ('create', '创建'),
        ('renewal', '续签'),
        ('subject_change', '主体变更'),
        ('attachment_replace', '附件替换'),
        ('info_update', '信息更新'),
    ]
    
    contract = models.ForeignKey(
        Contract,
        on_delete=models.CASCADE,
        related_name='versions',
        verbose_name='合同'
    )
    version_number = models.CharField(max_length=20, verbose_name='版本号')
    change_type = models.CharField(
        max_length=20,
        choices=CHANGE_TYPE_CHOICES,
        default='create',
        verbose_name='变更类型'
    )
    change_reason = models.TextField(blank=True, null=True, verbose_name='变更原因')
    contract_type = models.CharField(max_length=20, blank=True, null=True, verbose_name='合同类型')
    start_date = models.DateField(verbose_name='开始日期')
    end_date = models.DateField(verbose_name='结束日期')
    attachment_url = models.URLField(
        blank=True,
        null=True,
        verbose_name='附件URL'
    )
    company_name = models.CharField(max_length=200, blank=True, null=True, verbose_name='公司名称')
    remarks = models.TextField(blank=True, null=True, verbose_name='备注')
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_versions',
        verbose_name='创建人'
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    
    class Meta:
        db_table = 'contract_versions'
        verbose_name = '合同版本'
        verbose_name_plural = '合同版本'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.contract.contract_no} - v{self.version_number}"


class RenewalTask(models.Model):
    """续签待办模型"""
    
    STATUS_CHOICES = [
        ('pending', '待处理'),
        ('in_progress', '处理中'),
        ('completed', '已完成'),
        ('cancelled', '已取消'),
    ]
    
    contract = models.ForeignKey(
        Contract,
        on_delete=models.CASCADE,
        related_name='renewal_tasks',
        verbose_name='合同'
    )
    task_no = models.CharField(
        max_length=50,
        unique=True,
        verbose_name='待办编号'
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending',
        verbose_name='状态'
    )
    expiry_date = models.DateField(verbose_name='到期日期')
    reminder_days = models.IntegerField(default=30, verbose_name='提前提醒天数')
    assigned_to = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='assigned_renewal_tasks',
        verbose_name='指派给'
    )
    completed_at = models.DateTimeField(blank=True, null=True, verbose_name='完成时间')
    completed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='completed_renewal_tasks',
        verbose_name='完成人'
    )
    remarks = models.TextField(blank=True, null=True, verbose_name='备注')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    
    class Meta:
        db_table = 'renewal_tasks'
        verbose_name = '续签待办'
        verbose_name_plural = '续签待办'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.task_no} - {self.get_status_display()}"


class AuditLog(models.Model):
    """审计日志模型"""
    
    ACTION_CHOICES = [
        ('login', '登录'),
        ('logout', '登出'),
        ('create', '创建'),
        ('update', '更新'),
        ('view', '查看'),
        ('delete', '删除'),
        ('upload', '上传'),
        ('download', '下载'),
        ('renewal', '续签'),
        ('scan', '扫描'),
        ('complete_task', '完成待办'),
    ]
    
    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='audit_logs',
        verbose_name='操作用户'
    )
    action = models.CharField(
        max_length=20,
        choices=ACTION_CHOICES,
        verbose_name='操作类型'
    )
    object_type = models.CharField(max_length=50, blank=True, null=True, verbose_name='对象类型')
    object_id = models.BigIntegerField(blank=True, null=True, verbose_name='对象ID')
    object_name = models.CharField(max_length=200, blank=True, null=True, verbose_name='对象名称')
    details = models.TextField(blank=True, null=True, verbose_name='操作详情')
    ip_address = models.CharField(max_length=50, blank=True, null=True, verbose_name='IP地址')
    user_agent = models.CharField(max_length=500, blank=True, null=True, verbose_name='用户代理')
    success = models.BooleanField(default=True, verbose_name='是否成功')
    error_message = models.TextField(blank=True, null=True, verbose_name='错误信息')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='操作时间')
    
    class Meta:
        db_table = 'audit_logs'
        verbose_name = '审计日志'
        verbose_name_plural = '审计日志'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.username if self.user else 'System'} - {self.get_action_display()} at {self.created_at}"
