from rest_framework import permissions


class IsContractHR(permissions.BasePermission):
    """
    权限类：合同专员（contract_hr）
    可以管理合同、员工、续签待办等
    """
    
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'contract_hr'


class IsLegalViewer(permissions.BasePermission):
    """
    权限类：法务查看（legal_viewer）
    可以查看合同，但不能修改
    """
    
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'legal_viewer'


class IsEmployee(permissions.BasePermission):
    """
    权限类：员工（employee）
    只能查看自己的合同摘要
    """
    
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'employee'


class IsAuditor(permissions.BasePermission):
    """
    权限类：审计员（auditor）
    可以查看审计日志
    """
    
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'auditor'


class CanManageContracts(permissions.BasePermission):
    """
    权限类：可以管理合同
    contract_hr 可以管理，legal_viewer 只能查看
    """
    
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        
        # 合同专员可以管理
        if request.user.role == 'contract_hr':
            return True
        
        # 法务查看只能查看（GET、HEAD、OPTIONS）
        if request.user.role == 'legal_viewer' and request.method in permissions.SAFE_METHODS:
            return True
        
        return False
    
    def has_object_permission(self, request, view, obj):
        return self.has_permission(request, view)


class CanViewOwnContract(permissions.BasePermission):
    """
    权限类：员工只能查看自己的合同摘要
    """
    
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'employee'
    
    def has_object_permission(self, request, view, obj):
        # 检查合同是否属于当前用户
        if not hasattr(request.user, 'employee_profile'):
            return False
        
        employee = request.user.employee_profile
        return obj.employee == employee


class CanViewAuditLogs(permissions.BasePermission):
    """
    权限类：可以查看审计日志
    contract_hr 和 auditor 可以查看
    """
    
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        
        return request.user.role in ['contract_hr', 'auditor']


class CanAccessAttachment(permissions.BasePermission):
    """
    权限类：可以访问合同附件
    只有 contract_hr 和 legal_viewer 可以访问附件
    员工不能下载附件
    """
    
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        
        # 员工不能访问附件
        if request.user.role == 'employee':
            return False
        
        # contract_hr 和 legal_viewer 可以访问
        return request.user.role in ['contract_hr', 'legal_viewer']


class CanManageRenewalTasks(permissions.BasePermission):
    """
    权限类：可以管理续签待办
    只有 contract_hr 可以管理
    """
    
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        
        return request.user.role == 'contract_hr'


class CanViewEmployees(permissions.BasePermission):
    """
    权限类：可以查看员工列表
    contract_hr 和 legal_viewer 可以查看
    """
    
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        
        return request.user.role in ['contract_hr', 'legal_viewer']


class CanManageEmployees(permissions.BasePermission):
    """
    权限类：可以管理员工
    只有 contract_hr 可以管理
    """
    
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        
        return request.user.role == 'contract_hr'


class CanTriggerScan(permissions.BasePermission):
    """
    权限类：可以触发到期扫描
    只有 contract_hr 可以触发
    """
    
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        
        return request.user.role == 'contract_hr'


class CanViewContractVersions(permissions.BasePermission):
    """
    权限类：可以查看合同版本
    contract_hr 和 legal_viewer 可以查看
    """
    
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        
        return request.user.role in ['contract_hr', 'legal_viewer']
