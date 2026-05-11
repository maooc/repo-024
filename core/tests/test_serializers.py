"""
序列化器重构回归测试

测试覆盖：
1. 工具函数测试 - calculate_days_until_expiry, get_employee_name_from_contract
2. ContractListSerializer 测试 - 合同列表序列化器
3. RenewalTaskListSerializer 测试 - 续签待办列表序列化器
4. EmployeeContractSummarySerializer 测试 - 员工合同摘要序列化器
"""

from django.test import TestCase
from django.utils import timezone
from django.contrib.auth import get_user_model

from core.models import Employee, Contract, RenewalTask
from core.serializers import (
    calculate_days_until_expiry,
    get_employee_name_from_contract,
    ContractListSerializer,
    RenewalTaskListSerializer,
    EmployeeContractSummarySerializer,
)

User = get_user_model()


class UtilityFunctionsTest(TestCase):
    """工具函数测试"""
    
    def setUp(self):
        self.today = timezone.localdate()
    
    def test_calculate_days_until_expiry_future_date(self):
        """测试计算未来日期的剩余天数"""
        future_date = self.today + timezone.timedelta(days=15)
        days = calculate_days_until_expiry(future_date)
        self.assertEqual(days, 15)
    
    def test_calculate_days_until_expiry_today(self):
        """测试计算今天到期的剩余天数"""
        days = calculate_days_until_expiry(self.today)
        self.assertEqual(days, 0)
    
    def test_calculate_days_until_expiry_past_date(self):
        """测试计算过去日期的剩余天数（应返回0）"""
        past_date = self.today - timezone.timedelta(days=5)
        days = calculate_days_until_expiry(past_date)
        self.assertEqual(days, 0)
    
    def test_calculate_days_until_expiry_none(self):
        """测试日期为None时的处理"""
        days = calculate_days_until_expiry(None)
        self.assertIsNone(days)


class SerializerContractFieldsTest(TestCase):
    """序列化器合同相关字段测试"""
    
    def setUp(self):
        """初始化测试数据"""
        self.hr_user = User.objects.create_user(
            username='test_hr',
            password='Test123456!',
            role='contract_hr'
        )
        
        self.employee_user = User.objects.create_user(
            username='test_emp',
            password='Test123456!',
            role='employee'
        )
        
        self.employee = Employee.objects.create(
            user=self.employee_user,
            employee_id='EMP001',
            name='张三',
            gender='male',
            department='技术部',
            position='开发工程师',
            is_active=True
        )
        
        self.today = timezone.localdate()
        self.start_date = self.today - timezone.timedelta(days=365)
    
    def test_contract_list_serializer_days_until_expiry(self):
        """测试 ContractListSerializer 的 days_until_expiry 字段"""
        end_date = self.today + timezone.timedelta(days=20)
        contract = Contract.objects.create(
            employee=self.employee,
            contract_no='HT-TEST-001',
            contract_type='labor',
            status='active',
            start_date=self.start_date,
            end_date=end_date,
            company_name='测试公司',
            created_by=self.hr_user
        )
        
        serializer = ContractListSerializer(instance=contract)
        data = serializer.data
        
        self.assertIn('days_until_expiry', data)
        self.assertEqual(data['days_until_expiry'], 20)
    
    def test_contract_list_serializer_is_expiring_soon_true(self):
        """测试 ContractListSerializer 的 is_expiring_soon 字段（30天内到期返回True）"""
        end_date = self.today + timezone.timedelta(days=15)
        contract = Contract.objects.create(
            employee=self.employee,
            contract_no='HT-TEST-002',
            contract_type='labor',
            status='active',
            start_date=self.start_date,
            end_date=end_date,
            company_name='测试公司',
            created_by=self.hr_user
        )
        
        serializer = ContractListSerializer(instance=contract)
        data = serializer.data
        
        self.assertIn('is_expiring_soon', data)
        self.assertTrue(data['is_expiring_soon'])
    
    def test_contract_list_serializer_is_expiring_soon_false(self):
        """测试 ContractListSerializer 的 is_expiring_soon 字段（超过30天返回False）"""
        end_date = self.today + timezone.timedelta(days=60)
        contract = Contract.objects.create(
            employee=self.employee,
            contract_no='HT-TEST-003',
            contract_type='labor',
            status='active',
            start_date=self.start_date,
            end_date=end_date,
            company_name='测试公司',
            created_by=self.hr_user
        )
        
        serializer = ContractListSerializer(instance=contract)
        data = serializer.data
        
        self.assertIn('is_expiring_soon', data)
        self.assertFalse(data['is_expiring_soon'])
    
    def test_contract_list_serializer_employee_name(self):
        """测试 ContractListSerializer 的 employee_name 字段"""
        end_date = self.today + timezone.timedelta(days=30)
        contract = Contract.objects.create(
            employee=self.employee,
            contract_no='HT-TEST-004',
            contract_type='labor',
            status='active',
            start_date=self.start_date,
            end_date=end_date,
            company_name='测试公司',
            created_by=self.hr_user
        )
        
        serializer = ContractListSerializer(instance=contract)
        data = serializer.data
        
        self.assertIn('employee_name', data)
        self.assertEqual(data['employee_name'], '张三')
    
    def test_contract_list_serializer_expired_contract(self):
        """测试 ContractListSerializer 处理已过期合同"""
        end_date = self.today - timezone.timedelta(days=10)
        contract = Contract.objects.create(
            employee=self.employee,
            contract_no='HT-TEST-005',
            contract_type='labor',
            status='active',
            start_date=self.start_date,
            end_date=end_date,
            company_name='测试公司',
            created_by=self.hr_user
        )
        
        serializer = ContractListSerializer(instance=contract)
        data = serializer.data
        
        self.assertEqual(data['days_until_expiry'], 0)
        self.assertFalse(data['is_expiring_soon'])
    
    def test_employee_contract_summary_serializer(self):
        """测试 EmployeeContractSummarySerializer 的所有计算字段"""
        end_date = self.today + timezone.timedelta(days=25)
        contract = Contract.objects.create(
            employee=self.employee,
            contract_no='HT-TEST-006',
            contract_type='labor',
            status='active',
            start_date=self.start_date,
            end_date=end_date,
            company_name='测试公司',
            created_by=self.hr_user
        )
        
        serializer = EmployeeContractSummarySerializer(instance=contract)
        data = serializer.data
        
        self.assertIn('days_until_expiry', data)
        self.assertEqual(data['days_until_expiry'], 25)
        self.assertIn('is_expiring_soon', data)
        self.assertTrue(data['is_expiring_soon'])
        
        self.assertIn('contract_no', data)
        self.assertEqual(data['contract_no'], 'HT-TEST-006')
        self.assertIn('company_name', data)
        self.assertEqual(data['company_name'], '测试公司')


class RenewalTaskSerializerTest(TestCase):
    """续签待办序列化器测试"""
    
    def setUp(self):
        """初始化测试数据"""
        self.hr_user = User.objects.create_user(
            username='test_hr',
            password='Test123456!',
            role='contract_hr'
        )
        
        self.employee_user = User.objects.create_user(
            username='test_emp',
            password='Test123456!',
            role='employee'
        )
        
        self.employee = Employee.objects.create(
            user=self.employee_user,
            employee_id='EMP002',
            name='李四',
            gender='female',
            department='市场部',
            position='产品经理',
            is_active=True
        )
        
        self.today = timezone.localdate()
        self.start_date = self.today - timezone.timedelta(days=365)
        self.end_date = self.today + timezone.timedelta(days=20)
        
        self.contract = Contract.objects.create(
            employee=self.employee,
            contract_no='HT-TEST-TASK-001',
            contract_type='labor',
            status='active',
            start_date=self.start_date,
            end_date=self.end_date,
            company_name='测试公司',
            created_by=self.hr_user
        )
    
    def test_renewal_task_list_serializer_days_until_expiry(self):
        """测试 RenewalTaskListSerializer 的 days_until_expiry 字段"""
        expiry_date = self.today + timezone.timedelta(days=15)
        task = RenewalTask.objects.create(
            contract=self.contract,
            task_no='RW-TEST-001',
            status='pending',
            expiry_date=expiry_date,
            reminder_days=30
        )
        
        serializer = RenewalTaskListSerializer(instance=task)
        data = serializer.data
        
        self.assertIn('days_until_expiry', data)
        self.assertEqual(data['days_until_expiry'], 15)
    
    def test_renewal_task_list_serializer_employee_name(self):
        """测试 RenewalTaskListSerializer 的 employee_name 字段"""
        expiry_date = self.today + timezone.timedelta(days=15)
        task = RenewalTask.objects.create(
            contract=self.contract,
            task_no='RW-TEST-002',
            status='pending',
            expiry_date=expiry_date,
            reminder_days=30
        )
        
        serializer = RenewalTaskListSerializer(instance=task)
        data = serializer.data
        
        self.assertIn('employee_name', data)
        self.assertEqual(data['employee_name'], '李四')
    
    def test_renewal_task_list_serializer_expired_task(self):
        """测试 RenewalTaskListSerializer 处理已过期的待办"""
        expiry_date = self.today - timezone.timedelta(days=5)
        task = RenewalTask.objects.create(
            contract=self.contract,
            task_no='RW-TEST-003',
            status='pending',
            expiry_date=expiry_date,
            reminder_days=30
        )
        
        serializer = RenewalTaskListSerializer(instance=task)
        data = serializer.data
        
        self.assertEqual(data['days_until_expiry'], 0)
    
    def test_renewal_task_list_serializer_contract_no(self):
        """测试 RenewalTaskListSerializer 的 contract_no 字段"""
        expiry_date = self.today + timezone.timedelta(days=10)
        task = RenewalTask.objects.create(
            contract=self.contract,
            task_no='RW-TEST-004',
            status='in_progress',
            expiry_date=expiry_date,
            reminder_days=30
        )
        
        serializer = RenewalTaskListSerializer(instance=task)
        data = serializer.data
        
        self.assertIn('contract_no', data)
        self.assertEqual(data['contract_no'], 'HT-TEST-TASK-001')
        self.assertIn('task_no', data)
        self.assertEqual(data['task_no'], 'RW-TEST-004')
        self.assertIn('status', data)
        self.assertEqual(data['status'], 'in_progress')


class SerializerListTest(TestCase):
    """序列化器列表数据测试"""
    
    def setUp(self):
        """初始化测试数据"""
        self.hr_user = User.objects.create_user(
            username='test_hr_list',
            password='Test123456!',
            role='contract_hr'
        )
        
        self.employee_user1 = User.objects.create_user(
            username='test_emp_list_1',
            password='Test123456!',
            role='employee'
        )
        
        self.employee_user2 = User.objects.create_user(
            username='test_emp_list_2',
            password='Test123456!',
            role='employee'
        )
        
        self.employee1 = Employee.objects.create(
            user=self.employee_user1,
            employee_id='EMP-LIST-001',
            name='王五',
            gender='male',
            department='技术部',
            position='架构师',
            is_active=True
        )
        
        self.employee2 = Employee.objects.create(
            user=self.employee_user2,
            employee_id='EMP-LIST-002',
            name='赵六',
            gender='female',
            department='产品部',
            position='产品总监',
            is_active=True
        )
        
        self.today = timezone.localdate()
        self.start_date = self.today - timezone.timedelta(days=365)
    
    def test_contract_list_serializer_multiple_contracts(self):
        """测试 ContractListSerializer 序列化多个合同"""
        Contract.objects.create(
            employee=self.employee1,
            contract_no='HT-LIST-001',
            contract_type='labor',
            status='active',
            start_date=self.start_date,
            end_date=self.today + timezone.timedelta(days=10),
            company_name='公司A',
            created_by=self.hr_user
        )
        
        Contract.objects.create(
            employee=self.employee2,
            contract_no='HT-LIST-002',
            contract_type='labor',
            status='active',
            start_date=self.start_date,
            end_date=self.today + timezone.timedelta(days=60),
            company_name='公司B',
            created_by=self.hr_user
        )
        
        contracts = Contract.objects.all().order_by('contract_no')
        serializer = ContractListSerializer(instance=contracts, many=True)
        data = serializer.data
        
        self.assertEqual(len(data), 2)
        
        self.assertEqual(data[0]['employee_name'], '王五')
        self.assertEqual(data[0]['days_until_expiry'], 10)
        self.assertTrue(data[0]['is_expiring_soon'])
        
        self.assertEqual(data[1]['employee_name'], '赵六')
        self.assertEqual(data[1]['days_until_expiry'], 60)
        self.assertFalse(data[1]['is_expiring_soon'])
    
    def test_renewal_task_list_serializer_multiple_tasks(self):
        """测试 RenewalTaskListSerializer 序列化多个待办"""
        contract1 = Contract.objects.create(
            employee=self.employee1,
            contract_no='HT-TASK-LIST-001',
            contract_type='labor',
            status='active',
            start_date=self.start_date,
            end_date=self.today + timezone.timedelta(days=20),
            company_name='公司A',
            created_by=self.hr_user
        )
        
        contract2 = Contract.objects.create(
            employee=self.employee2,
            contract_no='HT-TASK-LIST-002',
            contract_type='labor',
            status='active',
            start_date=self.start_date,
            end_date=self.today + timezone.timedelta(days=45),
            company_name='公司B',
            created_by=self.hr_user
        )
        
        RenewalTask.objects.create(
            contract=contract1,
            task_no='RW-LIST-001',
            status='pending',
            expiry_date=self.today + timezone.timedelta(days=20),
            reminder_days=30
        )
        
        RenewalTask.objects.create(
            contract=contract2,
            task_no='RW-LIST-002',
            status='completed',
            expiry_date=self.today - timezone.timedelta(days=5),
            reminder_days=30
        )
        
        tasks = RenewalTask.objects.all().order_by('task_no')
        serializer = RenewalTaskListSerializer(instance=tasks, many=True)
        data = serializer.data
        
        self.assertEqual(len(data), 2)
        
        self.assertEqual(data[0]['employee_name'], '王五')
        self.assertEqual(data[0]['contract_no'], 'HT-TASK-LIST-001')
        self.assertEqual(data[0]['days_until_expiry'], 20)
        self.assertEqual(data[0]['status'], 'pending')
        
        self.assertEqual(data[1]['employee_name'], '赵六')
        self.assertEqual(data[1]['contract_no'], 'HT-TASK-LIST-002')
        self.assertEqual(data[1]['days_until_expiry'], 0)
        self.assertEqual(data[1]['status'], 'completed')


class EmployeeContractSummaryTest(TestCase):
    """员工合同摘要序列化器详细测试"""
    
    def setUp(self):
        self.hr_user = User.objects.create_user(
            username='test_hr_summary',
            password='Test123456!',
            role='contract_hr'
        )
        
        self.employee_user = User.objects.create_user(
            username='test_emp_summary',
            password='Test123456!',
            role='employee'
        )
        
        self.employee = Employee.objects.create(
            user=self.employee_user,
            employee_id='EMP-SUMMARY-001',
            name='孙七',
            gender='male',
            department='财务部',
            position='财务总监',
            is_active=True
        )
        
        self.today = timezone.localdate()
        self.start_date = self.today - timezone.timedelta(days=730)
    
    def test_employee_contract_summary_all_fields(self):
        """测试 EmployeeContractSummarySerializer 的所有字段"""
        end_date = self.today + timezone.timedelta(days=45)
        contract = Contract.objects.create(
            employee=self.employee,
            contract_no='HT-SUMMARY-001',
            contract_type='labor',
            status='active',
            start_date=self.start_date,
            end_date=end_date,
            company_name='测试公司有限公司',
            created_by=self.hr_user
        )
        
        serializer = EmployeeContractSummarySerializer(instance=contract)
        data = serializer.data
        
        expected_fields = [
            'id', 'contract_no', 'contract_type', 'contract_type_display',
            'status', 'status_display', 'start_date', 'end_date',
            'company_name', 'is_expiring_soon', 'days_until_expiry'
        ]
        
        for field in expected_fields:
            self.assertIn(field, data)
        
        self.assertEqual(data['contract_no'], 'HT-SUMMARY-001')
        self.assertEqual(data['contract_type'], 'labor')
        self.assertEqual(data['contract_type_display'], '劳动合同')
        self.assertEqual(data['status'], 'active')
        self.assertEqual(data['status_display'], '生效中')
        self.assertEqual(data['company_name'], '测试公司有限公司')
        self.assertEqual(data['days_until_expiry'], 45)
        self.assertFalse(data['is_expiring_soon'])
    
    def test_employee_contract_summary_expiring_soon(self):
        """测试 EmployeeContractSummarySerializer 即将到期的情况"""
        end_date = self.today + timezone.timedelta(days=25)
        contract = Contract.objects.create(
            employee=self.employee,
            contract_no='HT-SUMMARY-002',
            contract_type='internship',
            status='active',
            start_date=self.today - timezone.timedelta(days=60),
            end_date=end_date,
            company_name='实习公司',
            created_by=self.hr_user
        )
        
        serializer = EmployeeContractSummarySerializer(instance=contract)
        data = serializer.data
        
        self.assertEqual(data['contract_type_display'], '实习协议')
        self.assertEqual(data['days_until_expiry'], 25)
        self.assertTrue(data['is_expiring_soon'])
