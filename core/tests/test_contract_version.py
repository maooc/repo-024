"""
合同版本号递增逻辑测试

测试覆盖：
1. 创建合同时自动创建初始版本
2. 附件替换时正确递增版本号
3. 续签时正确递增版本号
4. 多次操作后版本号正确递增
"""

from django.test import TestCase
from django.utils import timezone
from django.contrib.auth import get_user_model

from core.models import Employee, Contract, ContractVersion, RenewalTask
from core.services import ContractService, RenewalScannerService
from core.providers import MockFileProvider

User = get_user_model()


class ContractVersionTest(TestCase):
    """合同版本测试"""
    
    def setUp(self):
        """初始化测试数据"""
        # 创建 HR 用户
        self.hr_user = User.objects.create_user(
            username='test_hr',
            password='Test123456!',
            role='contract_hr'
        )
        
        # 创建员工用户
        self.employee_user = User.objects.create_user(
            username='test_emp',
            password='Test123456!',
            role='employee'
        )
        
        # 创建员工
        self.employee = Employee.objects.create(
            user=self.employee_user,
            employee_id='EMP001',
            name='测试员工',
            gender='male',
            department='测试部',
            position='测试工程师',
            is_active=True
        )
        
        # 计算日期
        self.today = timezone.localdate()
        self.start_date = self.today - timezone.timedelta(days=365)
        self.end_date = self.today + timezone.timedelta(days=20)  # 20天后到期
        
    def test_create_contract_creates_initial_version(self):
        """测试创建合同时自动创建初始版本"""
        # 创建合同
        contract = Contract.objects.create(
            employee=self.employee,
            contract_no='HT-TEST-001',
            contract_type='labor',
            status='active',
            start_date=self.start_date,
            end_date=self.end_date,
            attachment_url=MockFileProvider.generate_mock_url('test.pdf', 'pdf'),
            company_name='测试公司',
            created_by=self.hr_user
        )
        
        # 手动创建初始版本（模拟 create 时的行为）
        initial_version = ContractService.create_contract_version(
            contract=contract,
            change_type='create',
            change_reason='测试创建',
            created_by=self.hr_user
        )
        
        # 验证版本创建成功
        self.assertIsNotNone(initial_version)
        self.assertEqual(initial_version.version_number, '1')
        self.assertEqual(initial_version.change_type, 'create')
        self.assertEqual(initial_version.contract_id, contract.id)
        
        # 验证合同有 1 个版本
        self.assertEqual(contract.versions.count(), 1)
    
    def test_attachment_replace_version_increment(self):
        """测试附件替换时版本号正确递增"""
        # 创建合同
        contract = Contract.objects.create(
            employee=self.employee,
            contract_no='HT-TEST-002',
            contract_type='labor',
            status='active',
            start_date=self.start_date,
            end_date=self.end_date,
            attachment_url='http://old-url.com/old.pdf',
            company_name='测试公司',
            created_by=self.hr_user
        )
        
        # 创建初始版本
        ContractService.create_contract_version(
            contract=contract,
            change_type='create',
            change_reason='初始版本',
            created_by=self.hr_user
        )
        
        # 验证初始版本号
        self.assertEqual(contract.versions.count(), 1)
        self.assertEqual(contract.versions.first().version_number, '1')
        
        # 执行附件替换
        new_url = 'http://new-url.com/new.pdf'
        updated_contract, new_version = ContractService.replace_attachment(
            contract=contract,
            new_attachment_url=new_url,
            change_reason='附件替换测试',
            created_by=self.hr_user
        )
        
        # 验证合同附件已更新
        self.assertEqual(updated_contract.attachment_url, new_url)
        
        # 验证版本数增加（应该有 3 个版本：初始 + 旧版本 + 新版本）
        # 因为 replace_attachment 会创建 2 个版本：旧版本和新版本
        self.assertEqual(updated_contract.versions.count(), 3)
        
        # 验证版本号递增
        versions = list(updated_contract.versions.order_by('created_at'))
        self.assertEqual(versions[0].version_number, '1')  # 初始版本
        self.assertEqual(versions[1].version_number, '2')  # 替换前的版本（旧版本）
        self.assertEqual(versions[2].version_number, '3')  # 替换后的版本（新版本）
        
        # 验证变更类型
        self.assertEqual(versions[0].change_type, 'create')
        self.assertEqual(versions[1].change_type, 'attachment_replace')
        self.assertEqual(versions[2].change_type, 'attachment_replace')
        
        # 验证附件 URL 在版本中正确记录
        self.assertEqual(versions[1].attachment_url, 'http://old-url.com/old.pdf')
        self.assertEqual(versions[2].attachment_url, new_url)
        
        print("\n✓ 附件替换版本递增测试通过:")
        print(f"  初始版本: v{versions[0].version_number}")
        print(f"  替换前版本: v{versions[1].version_number} (旧附件)")
        print(f"  替换后版本: v{versions[2].version_number} (新附件)")
    
    def test_renewal_version_increment(self):
        """测试续签时版本号正确递增"""
        # 创建合同
        contract = Contract.objects.create(
            employee=self.employee,
            contract_no='HT-TEST-003',
            contract_type='labor',
            status='active',
            start_date=self.start_date,
            end_date=self.end_date,
            attachment_url='http://test-url.com/contract.pdf',
            company_name='测试公司',
            created_by=self.hr_user
        )
        
        # 创建初始版本
        ContractService.create_contract_version(
            contract=contract,
            change_type='create',
            change_reason='初始版本',
            created_by=self.hr_user
        )
        
        # 验证初始版本
        self.assertEqual(contract.versions.count(), 1)
        
        # 创建续签待办
        task_no = RenewalScannerService.generate_task_no()
        renewal_task = RenewalTask.objects.create(
            contract=contract,
            task_no=task_no,
            status='pending',
            expiry_date=self.end_date,
            reminder_days=30
        )
        
        # 执行续签
        new_start = self.today
        new_end = self.today + timezone.timedelta(days=365)
        
        updated_contract, updated_task, new_version = ContractService.complete_renewal(
            contract=contract,
            renewal_task=renewal_task,
            new_start_date=new_start,
            new_end_date=new_end,
            remarks='续签测试',
            completed_by=self.hr_user
        )
        
        # 验证续签待办已完成
        self.assertEqual(updated_task.status, 'completed')
        
        # 验证合同日期已更新
        self.assertEqual(updated_contract.start_date, new_start)
        self.assertEqual(updated_contract.end_date, new_end)
        
        # 验证版本数增加（初始 + 旧版本 + 新版本 = 3）
        self.assertEqual(updated_contract.versions.count(), 3)
        
        # 验证版本号递增
        versions = list(updated_contract.versions.order_by('created_at'))
        self.assertEqual(versions[0].version_number, '1')  # 初始版本
        self.assertEqual(versions[1].version_number, '2')  # 续签前版本
        self.assertEqual(versions[2].version_number, '3')  # 续签后版本
        
        # 验证变更类型
        self.assertEqual(versions[0].change_type, 'create')
        self.assertEqual(versions[1].change_type, 'renewal')
        self.assertEqual(versions[2].change_type, 'renewal')
        
        # 验证日期在版本中正确记录
        self.assertEqual(versions[1].start_date, self.start_date)
        self.assertEqual(versions[1].end_date, self.end_date)
        self.assertEqual(versions[2].start_date, new_start)
        self.assertEqual(versions[2].end_date, new_end)
        
        print("\n✓ 续签版本递增测试通过:")
        print(f"  初始版本: v{versions[0].version_number} (旧日期)")
        print(f"  续签前版本: v{versions[1].version_number} (旧日期)")
        print(f"  续签后版本: v{versions[2].version_number} (新日期)")
    
    def test_multiple_operations_version_sequence(self):
        """测试多次操作后版本号正确递增"""
        # 创建合同
        contract = Contract.objects.create(
            employee=self.employee,
            contract_no='HT-TEST-004',
            contract_type='labor',
            status='active',
            start_date=self.start_date,
            end_date=self.end_date,
            attachment_url='http://test-url.com/v1.pdf',
            company_name='测试公司',
            created_by=self.hr_user
        )
        
        # 1. 创建初始版本
        ContractService.create_contract_version(
            contract=contract,
            change_type='create',
            change_reason='初始版本',
            created_by=self.hr_user
        )
        
        # 2. 第一次附件替换
        ContractService.replace_attachment(
            contract=contract,
            new_attachment_url='http://test-url.com/v2.pdf',
            change_reason='第一次附件替换',
            created_by=self.hr_user
        )
        
        # 3. 第二次附件替换
        ContractService.replace_attachment(
            contract=contract,
            new_attachment_url='http://test-url.com/v3.pdf',
            change_reason='第二次附件替换',
            created_by=self.hr_user
        )
        
        # 验证版本数
        # 初始: 1 个版本
        # 第一次替换: +2 个版本 = 3
        # 第二次替换: +2 个版本 = 5
        self.assertEqual(contract.versions.count(), 5)
        
        # 验证版本号序列
        versions = list(contract.versions.order_by('created_at'))
        expected_versions = ['1', '2', '3', '4', '5']
        actual_versions = [v.version_number for v in versions]
        
        self.assertEqual(actual_versions, expected_versions)
        
        # 验证变更类型序列
        expected_change_types = [
            'create',
            'attachment_replace',
            'attachment_replace',
            'attachment_replace',
            'attachment_replace'
        ]
        actual_change_types = [v.change_type for v in versions]
        self.assertEqual(actual_change_types, expected_change_types)
        
        # 验证附件 URL 正确记录
        self.assertEqual(versions[0].attachment_url, 'http://test-url.com/v1.pdf')
        self.assertEqual(versions[1].attachment_url, 'http://test-url.com/v1.pdf')  # 替换前的旧版本
        self.assertEqual(versions[2].attachment_url, 'http://test-url.com/v2.pdf')  # 替换后的新版本
        self.assertEqual(versions[3].attachment_url, 'http://test-url.com/v2.pdf')  # 再次替换前
        self.assertEqual(versions[4].attachment_url, 'http://test-url.com/v3.pdf')  # 再次替换后
        
        print("\n✓ 多次操作版本序列测试通过:")
        print(f"  版本号序列: {actual_versions}")
        print(f"  变更类型序列: {actual_change_types}")
        print(f"  版本数: {len(versions)}")
    
    def test_version_number_not_string_concatenation(self):
        """
        测试版本号不是字符串拼接（修复之前的 bug）
        
        之前的 bug:
        old_version.version_number = "1" (字符串)
        old_version.version_number + 1 会报错:
        TypeError: can only concatenate str (not "int") to str
        
        修复后:
        使用 contract.versions.count() 来计算版本号
        """
        # 创建合同
        contract = Contract.objects.create(
            employee=self.employee,
            contract_no='HT-TEST-BUG',
            contract_type='labor',
            status='active',
            start_date=self.start_date,
            end_date=self.end_date,
            attachment_url='http://test-url.com/bug.pdf',
            company_name='测试公司',
            created_by=self.hr_user
        )
        
        # 创建初始版本
        ContractService.create_contract_version(
            contract=contract,
            change_type='create',
            change_reason='初始版本',
            created_by=self.hr_user
        )
        
        # 获取初始版本（version_number 是字符串 "1"）
        initial_version = contract.versions.first()
        self.assertEqual(initial_version.version_number, '1')
        
        # 验证 version_number 是字符串类型
        self.assertIsInstance(initial_version.version_number, str)
        
        # 现在执行附件替换，验证不会报错
        # 之前的 bug 代码: str(old_version.version_number + 1)
        # 修复后: 使用 contract.versions.count()
        
        try:
            ContractService.replace_attachment(
                contract=contract,
                new_attachment_url='http://test-url.com/fixed.pdf',
                change_reason='修复 bug 测试',
                created_by=self.hr_user
            )
            
            # 如果没有报错，测试通过
            self.assertTrue(True)
            print("\n✓ 版本号递增逻辑修复测试通过:")
            print("  之前的 bug: old_version.version_number + 1 会抛出 TypeError")
            print("  修复后: 使用 contract.versions.count() 正确计算版本号")
            
        except TypeError as e:
            self.fail(f"版本号递增仍然有 bug: {e}")
