"""
序列化器重构单元测试（不依赖数据库）

测试覆盖：
1. 工具函数测试 - calculate_days_until_expiry
2. Mixin 类方法测试 - 验证逻辑正确性
"""

import os
import sys
import unittest
from unittest.mock import MagicMock, PropertyMock
from datetime import date, timedelta

# 设置 Django 环境
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'contract_system.settings')

import django
django.setup()

from django.utils import timezone
from core.serializers import (
    calculate_days_until_expiry,
    ContractExpiryMixin,
    RenewalTaskExpiryMixin,
    RenewalTaskEmployeeMixin,
)


class TestCalculateDaysUntilExpiry(unittest.TestCase):
    """测试 calculate_days_until_expiry 工具函数"""
    
    def setUp(self):
        self.today = date.today()
    
    def test_future_date_returns_positive_days(self):
        """未来日期返回正的天数"""
        future_date = self.today + timedelta(days=15)
        result = calculate_days_until_expiry(future_date)
        self.assertEqual(result, 15)
    
    def test_today_returns_zero(self):
        """今天返回0"""
        result = calculate_days_until_expiry(self.today)
        self.assertEqual(result, 0)
    
    def test_past_date_returns_zero(self):
        """过去的日期返回0"""
        past_date = self.today - timedelta(days=5)
        result = calculate_days_until_expiry(past_date)
        self.assertEqual(result, 0)
    
    def test_none_returns_none(self):
        """None 返回 None"""
        result = calculate_days_until_expiry(None)
        self.assertIsNone(result)
    
    def test_one_day_before_expiry(self):
        """到期前1天"""
        future_date = self.today + timedelta(days=1)
        result = calculate_days_until_expiry(future_date)
        self.assertEqual(result, 1)
    
    def test_one_day_after_expiry(self):
        """到期后1天返回0"""
        past_date = self.today - timedelta(days=1)
        result = calculate_days_until_expiry(past_date)
        self.assertEqual(result, 0)


class TestContractExpiryMixin(unittest.TestCase):
    """测试 ContractExpiryMixin"""
    
    def setUp(self):
        self.mixin = ContractExpiryMixin()
        self.today = date.today()
    
    def test_get_days_until_expiry_with_end_date(self):
        """测试 get_days_until_expiry 方法"""
        mock_obj = MagicMock()
        mock_obj.end_date = self.today + timedelta(days=25)
        
        result = self.mixin.get_days_until_expiry(mock_obj)
        self.assertEqual(result, 25)
    
    def test_get_days_until_expiry_with_expired_date(self):
        """测试 get_days_until_expiry 处理过期日期"""
        mock_obj = MagicMock()
        mock_obj.end_date = self.today - timedelta(days=10)
        
        result = self.mixin.get_days_until_expiry(mock_obj)
        self.assertEqual(result, 0)
    
    def test_get_days_until_expiry_with_none_date(self):
        """测试 get_days_until_expiry 处理 None 日期"""
        mock_obj = MagicMock()
        mock_obj.end_date = None
        
        result = self.mixin.get_days_until_expiry(mock_obj)
        self.assertIsNone(result)
    
    def test_get_is_expiring_soon_delegates_to_object(self):
        """测试 get_is_expiring_soon 委托给对象的 is_expiring_soon 方法"""
        mock_obj = MagicMock()
        mock_obj.is_expiring_soon.return_value = True
        
        result = self.mixin.get_is_expiring_soon(mock_obj)
        self.assertTrue(result)
        mock_obj.is_expiring_soon.assert_called_once()
    
    def test_get_is_expiring_soon_returns_false(self):
        """测试 get_is_expiring_soon 返回 False 的情况"""
        mock_obj = MagicMock()
        mock_obj.is_expiring_soon.return_value = False
        
        result = self.mixin.get_is_expiring_soon(mock_obj)
        self.assertFalse(result)


class TestRenewalTaskExpiryMixin(unittest.TestCase):
    """测试 RenewalTaskExpiryMixin"""
    
    def setUp(self):
        self.mixin = RenewalTaskExpiryMixin()
        self.today = date.today()
    
    def test_get_days_until_expiry_with_expiry_date(self):
        """测试 get_days_until_expiry 使用 expiry_date 字段"""
        mock_obj = MagicMock()
        mock_obj.expiry_date = self.today + timedelta(days=15)
        
        result = self.mixin.get_days_until_expiry(mock_obj)
        self.assertEqual(result, 15)
    
    def test_get_days_until_expiry_with_expired_expiry_date(self):
        """测试 get_days_until_expiry 处理过期的 expiry_date"""
        mock_obj = MagicMock()
        mock_obj.expiry_date = self.today - timedelta(days=5)
        
        result = self.mixin.get_days_until_expiry(mock_obj)
        self.assertEqual(result, 0)
    
    def test_expiry_date_field_attribute(self):
        """测试 expiry_date_field 属性正确设置为 'expiry_date'"""
        self.assertEqual(self.mixin.expiry_date_field, 'expiry_date')


class TestRenewalTaskEmployeeMixin(unittest.TestCase):
    """测试 RenewalTaskEmployeeMixin"""
    
    def setUp(self):
        self.mixin = RenewalTaskEmployeeMixin()
    
    def test_get_employee_name_with_complete_chain(self):
        """测试完整的关联链：task -> contract -> employee -> name"""
        mock_employee = MagicMock()
        mock_employee.name = '张三'
        
        mock_contract = MagicMock()
        mock_contract.employee = mock_employee
        
        mock_task = MagicMock()
        mock_task.contract = mock_contract
        
        result = self.mixin.get_employee_name(mock_task)
        self.assertEqual(result, '张三')
    
    def test_get_employee_name_with_none_contract(self):
        """测试 contract 为 None 的情况"""
        mock_task = MagicMock()
        mock_task.contract = None
        
        result = self.mixin.get_employee_name(mock_task)
        self.assertIsNone(result)
    
    def test_get_employee_name_with_none_employee(self):
        """测试 contract.employee 为 None 的情况"""
        mock_contract = MagicMock()
        mock_contract.employee = None
        
        mock_task = MagicMock()
        mock_task.contract = mock_contract
        
        result = self.mixin.get_employee_name(mock_task)
        self.assertIsNone(result)
    
    def test_get_employee_name_with_missing_contract(self):
        """测试没有 contract 属性的情况"""
        mock_task = MagicMock(spec=[])
        mock_task.contract = None
        
        result = self.mixin.get_employee_name(mock_task)
        self.assertIsNone(result)


class TestMixinInheritance(unittest.TestCase):
    """测试 Mixin 继承关系"""
    
    def test_contract_expiry_mixin_expiry_date_field(self):
        """测试 ContractExpiryMixin 使用 end_date"""
        self.assertEqual(ContractExpiryMixin.expiry_date_field, 'end_date')
    
    def test_renewal_task_expiry_mixin_expiry_date_field(self):
        """测试 RenewalTaskExpiryMixin 使用 expiry_date"""
        self.assertEqual(RenewalTaskExpiryMixin.expiry_date_field, 'expiry_date')
    
    def test_both_mixins_have_get_days_until_expiry(self):
        """测试两个 Mixin 都有 get_days_until_expiry 方法"""
        self.assertTrue(hasattr(ContractExpiryMixin, 'get_days_until_expiry'))
        self.assertTrue(hasattr(RenewalTaskExpiryMixin, 'get_days_until_expiry'))
    
    def test_contract_expiry_has_is_expiring_soon(self):
        """测试 ContractExpiryMixin 有 get_is_expiring_soon 方法"""
        self.assertTrue(hasattr(ContractExpiryMixin, 'get_is_expiring_soon'))
    
    def test_renewal_task_employee_has_get_employee_name(self):
        """测试 RenewalTaskEmployeeMixin 有 get_employee_name 方法"""
        self.assertTrue(hasattr(RenewalTaskEmployeeMixin, 'get_employee_name'))


class TestUtilityFunctionsEdgeCases(unittest.TestCase):
    """测试工具函数的边界情况"""
    
    def setUp(self):
        self.today = date.today()
    
    def test_large_positive_days(self):
        """测试很大的未来日期"""
        future_date = self.today + timedelta(days=365 * 10)  # 10年后
        result = calculate_days_until_expiry(future_date)
        self.assertEqual(result, 365 * 10)
    
    def test_large_negative_days(self):
        """测试很久以前的日期"""
        past_date = self.today - timedelta(days=365 * 10)  # 10年前
        result = calculate_days_until_expiry(past_date)
        self.assertEqual(result, 0)
    
    def test_exactly_zero_days(self):
        """测试正好是今天"""
        result = calculate_days_until_expiry(self.today)
        self.assertEqual(result, 0)
    
    def test_date_object_type(self):
        """测试确保函数正确处理 date 对象"""
        future_date = self.today + timedelta(days=5)
        result = calculate_days_until_expiry(future_date)
        self.assertIsInstance(result, int)
    
    def test_none_handling(self):
        """测试 None 的处理"""
        result = calculate_days_until_expiry(None)
        self.assertIsNone(result)


if __name__ == '__main__':
    print("=" * 60)
    print("Running Serializer Refactoring Unit Tests")
    print("=" * 60)
    
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    suite.addTests(loader.loadTestsFromTestCase(TestCalculateDaysUntilExpiry))
    suite.addTests(loader.loadTestsFromTestCase(TestContractExpiryMixin))
    suite.addTests(loader.loadTestsFromTestCase(TestRenewalTaskExpiryMixin))
    suite.addTests(loader.loadTestsFromTestCase(TestRenewalTaskEmployeeMixin))
    suite.addTests(loader.loadTestsFromTestCase(TestMixinInheritance))
    suite.addTests(loader.loadTestsFromTestCase(TestUtilityFunctionsEdgeCases))
    
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    print("\n" + "=" * 60)
    if result.wasSuccessful():
        print("✓ All tests passed!")
    else:
        print("✗ Some tests failed.")
    print(f"  Tests run: {result.testsRun}")
    print(f"  Failures: {len(result.failures)}")
    print(f"  Errors: {len(result.errors)}")
    print("=" * 60)
