from django.core.management.base import BaseCommand
from django.utils import timezone
from django.conf import settings
from core.models import User, Employee, Contract, ContractVersion, RenewalTask, AuditLog
from core.providers import MockFileProvider
from core.services import ContractService, RenewalScannerService


class Command(BaseCommand):
    help = 'Seed test data for the contract system'
    
    def handle(self, *args, **options):
        self.stdout.write('Starting data seeding...')
        
        # 检查是否已经存在数据
        if User.objects.filter(username='hr_zhang').exists():
            self.stdout.write(self.style.WARNING('Test data already exists. Skipping...'))
            return
        
        # 1. 创建测试用户
        self.stdout.write('Creating test users...')
        
        # 合同专员 (contract_hr)
        hr_zhang = User.objects.create_user(
            username='hr_zhang',
            email='hr_zhang@example.com',
            password='Test123456!',
            first_name='张',
            last_name='经理',
            role='contract_hr',
            is_active=True
        )
        self.stdout.write(f'  Created HR user: hr_zhang / Test123456!')
        
        # 法务查看 (legal_viewer)
        legal_li = User.objects.create_user(
            username='legal_li',
            email='legal_li@example.com',
            password='Test123456!',
            first_name='李',
            last_name='法务',
            role='legal_viewer',
            is_active=True
        )
        self.stdout.write(f'  Created Legal user: legal_li / Test123456!')
        
        # 员工用户 (employee)
        emp_wang = User.objects.create_user(
            username='emp_wang',
            email='wang@example.com',
            password='Test123456!',
            first_name='王',
            last_name='小明',
            role='employee',
            is_active=True
        )
        self.stdout.write(f'  Created Employee user: emp_wang / Test123456!')
        
        # 另一个员工用户 (用于测试访问他人合同)
        emp_zhao = User.objects.create_user(
            username='emp_zhao',
            email='zhao@example.com',
            password='Test123456!',
            first_name='赵',
            last_name='小红',
            role='employee',
            is_active=True
        )
        self.stdout.write(f'  Created Employee user: emp_zhao / Test123456!')
        
        # 审计员 (auditor)
        auditor_chen = User.objects.create_user(
            username='auditor_chen',
            email='chen@example.com',
            password='Test123456!',
            first_name='陈',
            last_name='审计',
            role='auditor',
            is_active=True
        )
        self.stdout.write(f'  Created Auditor user: auditor_chen / Test123456!')
        
        # 2. 创建测试员工
        self.stdout.write('Creating test employees...')
        
        # 王小明
        employee_wang = Employee.objects.create(
            user=emp_wang,
            employee_id='EMP2024001',
            name='王小明',
            gender='male',
            department='研发部',
            position='高级工程师',
            phone='13800138001',
            email='wang@example.com',
            entry_date='2022-01-15',
            is_active=True
        )
        self.stdout.write(f'  Created Employee: 王小明 (EMP2024001)')
        
        # 赵小红
        employee_zhao = Employee.objects.create(
            user=emp_zhao,
            employee_id='EMP2024002',
            name='赵小红',
            gender='female',
            department='市场部',
            position='市场经理',
            phone='13800138002',
            email='zhao@example.com',
            entry_date='2023-03-20',
            is_active=True
        )
        self.stdout.write(f'  Created Employee: 赵小红 (EMP2024002)')
        
        # 3. 创建测试合同
        self.stdout.write('Creating test contracts...')
        
        today = timezone.localdate()
        
        # 合同1: 王小明 - 即将到期（25天后到期）
        end_date_1 = today + timezone.timedelta(days=25)
        mock_url_1 = MockFileProvider.generate_mock_url('labor_contract_wang.pdf', 'pdf')
        
        contract_1 = Contract.objects.create(
            employee=employee_wang,
            contract_no='HT20240001',
            contract_type='labor',
            status='active',
            start_date='2023-05-20',
            end_date=end_date_1,
            attachment_url=mock_url_1,
            company_name='美味餐饮集团有限公司',
            remarks='首次签订的劳动合同',
            created_by=hr_zhang
        )
        
        # 创建初始版本
        ContractService.create_contract_version(
            contract=contract_1,
            change_type='create',
            change_reason='合同创建',
            created_by=hr_zhang
        )
        self.stdout.write(f'  Created Contract: HT20240001 (expires in 25 days)')
        
        # 合同2: 王小明 - 已过期
        mock_url_2 = MockFileProvider.generate_mock_url('old_contract_wang.pdf', 'pdf')
        
        contract_2 = Contract.objects.create(
            employee=employee_wang,
            contract_no='HT20230001',
            contract_type='labor',
            status='expired',
            start_date='2021-05-20',
            end_date='2023-05-19',
            attachment_url=mock_url_2,
            company_name='美味餐饮集团有限公司',
            remarks='已过期的旧合同',
            created_by=hr_zhang
        )
        
        ContractService.create_contract_version(
            contract=contract_2,
            change_type='create',
            change_reason='合同创建',
            created_by=hr_zhang
        )
        self.stdout.write(f'  Created Contract: HT20230001 (expired)')
        
        # 合同3: 赵小红 - 正常合同（180天后到期）
        end_date_3 = today + timezone.timedelta(days=180)
        mock_url_3 = MockFileProvider.generate_mock_url('labor_contract_zhao.pdf', 'pdf')
        
        contract_3 = Contract.objects.create(
            employee=employee_zhao,
            contract_no='HT20240002',
            contract_type='labor',
            status='active',
            start_date='2024-01-10',
            end_date=end_date_3,
            attachment_url=mock_url_3,
            company_name='美味餐饮集团有限公司',
            remarks='正常合同',
            created_by=hr_zhang
        )
        
        ContractService.create_contract_version(
            contract=contract_3,
            change_type='create',
            change_reason='合同创建',
            created_by=hr_zhang
        )
        self.stdout.write(f'  Created Contract: HT20240002 (expires in 180 days)')
        
        # 合同4: 赵小红 - 实习协议（即将到期，15天后到期）
        end_date_4 = today + timezone.timedelta(days=15)
        mock_url_4 = MockFileProvider.generate_mock_url('internship_agreement_zhao.pdf', 'pdf')
        
        contract_4 = Contract.objects.create(
            employee=employee_zhao,
            contract_no='HT20240003',
            contract_type='internship',
            status='active',
            start_date='2024-03-01',
            end_date=end_date_4,
            attachment_url=mock_url_4,
            company_name='美味餐饮集团有限公司',
            remarks='实习协议 - 即将到期',
            created_by=hr_zhang
        )
        
        ContractService.create_contract_version(
            contract=contract_4,
            change_type='create',
            change_reason='合同创建',
            created_by=hr_zhang
        )
        self.stdout.write(f'  Created Contract: HT20240003 (internship, expires in 15 days)')
        
        # 4. 触发扫描，创建续签待办
        self.stdout.write('Triggering expiry scan to create renewal tasks...')
        
        scan_result = RenewalScannerService.scan_expiring_contracts(triggered_by=hr_zhang)
        self.stdout.write(f'  Scan result: {scan_result["created_tasks_count"]} renewal tasks created')
        
        # 5. 创建审计日志示例
        self.stdout.write('Creating sample audit logs...')
        
        AuditLog.objects.create(
            user=hr_zhang,
            action='login',
            object_type='user',
            object_id=hr_zhang.id,
            object_name='hr_zhang',
            details='用户登录系统',
            ip_address='192.168.1.100',
            success=True
        )
        
        AuditLog.objects.create(
            user=hr_zhang,
            action='create',
            object_type='contract',
            object_id=contract_1.id,
            object_name=contract_1.contract_no,
            details=f'创建合同: {contract_1.contract_no}',
            ip_address='192.168.1.100',
            success=True
        )
        
        AuditLog.objects.create(
            user=emp_wang,
            action='view',
            object_type='contract',
            object_id=contract_1.id,
            object_name=contract_1.contract_no,
            details=f'员工查看自己的合同摘要: {contract_1.contract_no}',
            ip_address='192.168.1.101',
            success=True
        )
        
        self.stdout.write('  Sample audit logs created')
        
        self.stdout.write(self.style.SUCCESS('\nData seeding completed successfully!'))
        self.stdout.write('\n' + '='*50)
        self.stdout.write('Test Accounts:')
        self.stdout.write('='*50)
        self.stdout.write('1. Contract HR (合同专员):')
        self.stdout.write('   Username: hr_zhang')
        self.stdout.write('   Password: Test123456!')
        self.stdout.write('   Role: contract_hr')
        self.stdout.write('\n2. Legal Viewer (法务查看):')
        self.stdout.write('   Username: legal_li')
        self.stdout.write('   Password: Test123456!')
        self.stdout.write('   Role: legal_viewer')
        self.stdout.write('\n3. Employee 1 (员工):')
        self.stdout.write('   Username: emp_wang')
        self.stdout.write('   Password: Test123456!')
        self.stdout.write('   Role: employee')
        self.stdout.write('   Employee ID: EMP2024001')
        self.stdout.write('\n4. Employee 2 (员工):')
        self.stdout.write('   Username: emp_zhao')
        self.stdout.write('   Password: Test123456!')
        self.stdout.write('   Role: employee')
        self.stdout.write('   Employee ID: EMP2024002')
        self.stdout.write('\n5. Auditor (审计员):')
        self.stdout.write('   Username: auditor_chen')
        self.stdout.write('   Password: Test123456!')
        self.stdout.write('   Role: auditor')
        self.stdout.write('='*50)
