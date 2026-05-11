from django.urls import path, include
from rest_framework.routers import DefaultRouter

from core.views import (
    LoginViewSet, EmployeeViewSet, ContractViewSet,
    RenewalTaskViewSet, ContractVersionViewSet, AuditLogViewSet,
    EmployeeContractViewSet, MockFileViewSet, trigger_expiry_scan
)

router = DefaultRouter()

# 登录登出
router.register(r'auth', LoginViewSet, basename='auth')

# 员工管理
router.register(r'employees', EmployeeViewSet, basename='employee')

# 合同管理
router.register(r'contracts', ContractViewSet, basename='contract')

# 续签待办
router.register(r'renewal-tasks', RenewalTaskViewSet, basename='renewal-task')

# 合同版本
router.register(r'contract-versions', ContractVersionViewSet, basename='contract-version')

# 审计日志
router.register(r'audit-logs', AuditLogViewSet, basename='audit-log')

# 员工自己的合同
router.register(r'my-contracts', EmployeeContractViewSet, basename='my-contract')

# Mock 文件上传
router.register(r'mock-files', MockFileViewSet, basename='mock-file')

urlpatterns = [
    path('', include(router.urls)),
    
    # 触发到期扫描
    path('trigger-expiry-scan/', trigger_expiry_scan, name='trigger-expiry-scan'),
]
