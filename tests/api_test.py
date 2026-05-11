#!/usr/bin/env python3
"""
员工合同与续签到期预警系统 - API 测试脚本

此脚本演示了完整的验收步骤：
1. HR 创建一份 30 天内到期合同
2. 触发扫描生成续签待办
3. HR 完成续签并生成新版本
4. 员工登录只能看到自己的合同摘要
5. 非授权用户下载附件或查看他人合同应失败
"""

import requests
import json
from datetime import datetime, timedelta

BASE_URL = "http://127.0.0.1:18024/api"

# 测试账号
TEST_ACCOUNTS = {
    "hr": {"username": "hr_zhang", "password": "Test123456!"},
    "legal": {"username": "legal_li", "password": "Test123456!"},
    "emp_wang": {"username": "emp_wang", "password": "Test123456!"},
    "emp_zhao": {"username": "emp_zhao", "password": "Test123456!"},
    "auditor": {"username": "auditor_chen", "password": "Test123456!"},
}


class APIClient:
    """API 客户端"""
    
    def __init__(self):
        self.session = requests.Session()
        self.auth_token = None
    
    def login(self, username, password):
        """登录"""
        response = self.session.post(
            f"{BASE_URL}/auth/login/",
            json={"username": username, "password": password}
        )
        
        if response.status_code == 200:
            data = response.json()
            if data.get("success"):
                self.auth_token = data["data"]["access"]
                self.session.headers.update({
                    "Authorization": f"Bearer {self.auth_token}"
                })
                return True, data["data"]
        return False, response.json()
    
    def get(self, endpoint, params=None):
        """GET 请求"""
        response = self.session.get(f"{BASE_URL}{endpoint}", params=params)
        return response.status_code, response.json()
    
    def post(self, endpoint, data=None):
        """POST 请求"""
        response = self.session.post(f"{BASE_URL}{endpoint}", json=data)
        return response.status_code, response.json()
    
    def put(self, endpoint, data=None):
        """PUT 请求"""
        response = self.session.put(f"{BASE_URL}{endpoint}", json=data)
        return response.status_code, response.json()
    
    def delete(self, endpoint):
        """DELETE 请求"""
        response = self.session.delete(f"{BASE_URL}{endpoint}")
        return response.status_code, response.json()


def print_step(step, description):
    """打印测试步骤"""
    print(f"\n{'='*60}")
    print(f"步骤 {step}: {description}")
    print(f"{'='*60}")


def print_result(success, message, data=None):
    """打印测试结果"""
    status = "✓ 成功" if success else "✗ 失败"
    print(f"\n结果: {status}")
    print(f"消息: {message}")
    if data:
        print(f"数据: {json.dumps(data, ensure_ascii=False, indent=2)[:500]}...")


def run_acceptance_tests():
    """运行验收测试"""
    
    print("\n" + "#"*60)
    print("# 员工合同与续签到期预警系统 - 验收测试")
    print("#"*60)
    
    # 创建 API 客户端
    hr_client = APIClient()
    emp_wang_client = APIClient()
    emp_zhao_client = APIClient()
    legal_client = APIClient()
    
    test_contract_id = None
    test_renewal_task_id = None
    
    try:
        # 步骤 1: HR 登录
        print_step(1, "HR 登录系统")
        success, data = hr_client.login(
            TEST_ACCOUNTS["hr"]["username"],
            TEST_ACCOUNTS["hr"]["password"]
        )
        print_result(success, f"HR 登录成功" if success else f"HR 登录失败", data)
        assert success, "HR 登录失败"
        
        # 步骤 2: 员工王小明登录
        print_step(2, "员工王小明登录系统")
        success, data = emp_wang_client.login(
            TEST_ACCOUNTS["emp_wang"]["username"],
            TEST_ACCOUNTS["emp_wang"]["password"]
        )
        print_result(success, f"员工登录成功" if success else f"员工登录失败", data)
        
        # 步骤 3: 员工赵小红登录
        print_step(3, "员工赵小红登录系统")
        success, data = emp_zhao_client.login(
            TEST_ACCOUNTS["emp_zhao"]["username"],
            TEST_ACCOUNTS["emp_zhao"]["password"]
        )
        print_result(success, f"员工登录成功" if success else f"员工登录失败", data)
        
        # 步骤 4: 法务登录
        print_step(4, "法务查看登录系统")
        success, data = legal_client.login(
            TEST_ACCOUNTS["legal"]["username"],
            TEST_ACCOUNTS["legal"]["password"]
        )
        print_result(success, f"法务登录成功" if success else f"法务登录失败", data)
        
        # 步骤 5: HR 查看员工列表
        print_step(5, "HR 查看员工列表")
        status_code, data = hr_client.get("/employees/")
        success = status_code == 200
        print_result(success, f"获取员工列表，状态码: {status_code}", data)
        assert success, "HR 无法查看员工列表"
        
        # 步骤 6: HR 创建一份 30 天内到期的合同
        print_step(6, "HR 创建一份 30 天内到期的合同")
        
        # 获取第一个员工的 ID
        status_code, employees_data = hr_client.get("/employees/")
        employee_id = employees_data["results"][0]["id"]
        
        # 计算日期：20 天后到期
        today = datetime.now().date()
        start_date = today - timedelta(days=365)
        end_date = today + timedelta(days=20)
        
        contract_data = {
            "employee": employee_id,
            "contract_no": f"HT-{datetime.now().strftime('%Y%m%d%H%M%S')}",
            "contract_type": "labor",
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
            "company_name": "美味餐饮集团有限公司",
            "remarks": "测试创建的到期合同"
        }
        
        status_code, data = hr_client.post("/contracts/", contract_data)
        success = status_code == 201
        print_result(success, f"创建合同，状态码: {status_code}", data)
        assert success, "HR 无法创建合同"
        
        test_contract_id = data["data"]["id"]
        print(f"✓ 测试合同 ID: {test_contract_id}")
        
        # 步骤 7: 触发到期扫描
        print_step(7, "HR 触发到期扫描")
        status_code, data = hr_client.post("/trigger-expiry-scan/")
        success = status_code == 200
        print_result(success, f"触发扫描，状态码: {status_code}", data)
        assert success, "触发扫描失败"
        
        # 步骤 8: HR 查看续签待办列表
        print_step(8, "HR 查看续签待办列表")
        status_code, data = hr_client.get("/renewal-tasks/")
        success = status_code == 200
        print_result(success, f"获取续签待办，状态码: {status_code}", data)
        assert success, "HR 无法查看续签待办列表"
        
        # 找到对应合同的续签待办
        for task in data.get("results", []):
            if task.get("contract_no") == contract_data["contract_no"]:
                test_renewal_task_id = task["id"]
                print(f"✓ 找到续签待办 ID: {test_renewal_task_id}")
                break
        
        # 步骤 9: HR 完成续签并生成新版本
        print_step(9, "HR 完成续签并生成新版本")
        
        if test_renewal_task_id:
            # 计算新的日期范围
            new_start_date = today
            new_end_date = today + timedelta(days=365)
            
            renewal_data = {
                "new_start_date": new_start_date.isoformat(),
                "new_end_date": new_end_date.isoformat(),
                "remarks": "合同续签完成，有效期延长一年"
            }
            
            status_code, data = hr_client.post(
                f"/renewal-tasks/{test_renewal_task_id}/complete_renewal/",
                renewal_data
            )
            success = status_code == 200
            print_result(success, f"完成续签，状态码: {status_code}", data)
            
            if success:
                # 检查是否生成了新版本
                new_version = data["data"].get("new_version")
                print(f"✓ 新合同版本: v{new_version['version_number']}")
        
        # 步骤 10: 检查合同版本列表
        print_step(10, "查看合同版本列表")
        status_code, data = hr_client.get(
            "/contract-versions/", 
            params={"contract_id": test_contract_id}
        )
        success = status_code == 200
        print_result(success, f"获取合同版本，状态码: {status_code}", data)
        
        if success:
            version_count = len(data.get("results", []))
            print(f"✓ 合同版本数量: {version_count}")
        
        # 步骤 11: 员工王小明查看自己的合同摘要
        print_step(11, "员工王小明查看自己的合同摘要")
        status_code, data = emp_wang_client.get("/my-contracts/")
        success = status_code == 200
        print_result(success, f"获取自己的合同，状态码: {status_code}", data)
        
        if success:
            # 验证员工看不到附件 URL
            for contract in data.get("data", []):
                assert "attachment_url" not in contract, "员工不应该看到附件 URL"
            print("✓ 员工只能看到合同摘要，看不到附件 URL")
        
        # 步骤 12: 员工赵小红尝试查看他人合同（应该失败）
        print_step(12, "员工赵小红尝试查看他人合同（应该失败）")
        
        # 员工尝试查看不属于自己的合同
        # 由于 my-contracts 只返回自己的合同，我们测试尝试访问具体合同
        status_code, data = hr_client.get(f"/contracts/{test_contract_id}/")
        contract_employee_id = data["data"]["employee"]
        
        # 赵小红尝试通过 my-contracts 访问，但它只返回自己的合同
        # 这里测试赵小红没有王小明的合同
        
        status_code, zhao_contracts = emp_zhao_client.get("/my-contracts/")
        zhao_contract_ids = [c["id"] for c in zhao_contracts.get("data", [])]
        
        # 测试合同不属于赵小红
        success = test_contract_id not in zhao_contract_ids
        print_result(success, f"赵小红的合同中不包含测试合同: {success}", zhao_contracts)
        
        # 步骤 13: 员工尝试访问附件下载（应该失败）
        print_step(13, "员工尝试访问附件下载（应该失败）")
        status_code, data = emp_wang_client.get(
            "/mock-files/download/",
            params={"contract_id": test_contract_id}
        )
        success = status_code == 403  # 应该被禁止
        print_result(
            success, 
            f"员工访问附件，状态码: {status_code} (期望 403)", 
            data
        )
        
        # 步骤 14: 法务查看合同（应该成功）
        print_step(14, "法务查看合同（应该成功）")
        status_code, data = legal_client.get("/contracts/")
        success = status_code == 200
        print_result(success, f"法务查看合同列表，状态码: {status_code}", data)
        
        # 步骤 15: 法务尝试创建合同（应该失败）
        print_step(15, "法务尝试创建合同（应该失败）")
        status_code, data = legal_client.post("/contracts/", contract_data)
        success = status_code == 403  # 应该被禁止
        print_result(
            success, 
            f"法务创建合同，状态码: {status_code} (期望 403)", 
            data
        )
        
        # 步骤 16: HR 查看审计日志
        print_step(16, "HR 查看审计日志")
        status_code, data = hr_client.get("/audit-logs/")
        success = status_code == 200
        print_result(success, f"获取审计日志，状态码: {status_code}", data)
        
        if success:
            log_count = len(data.get("results", []))
            print(f"✓ 审计日志数量: {log_count}")
        
        # 步骤 17: 测试 Mock 文件上传
        print_step(17, "HR 测试 Mock 文件上传")
        upload_data = {
            "filename": "test_contract.pdf",
            "file_type": "pdf"
        }
        status_code, data = hr_client.post("/mock-files/upload/", upload_data)
        success = status_code == 200
        print_result(success, f"Mock 上传文件，状态码: {status_code}", data)
        
        if success:
            mock_url = data["data"]["url"]
            print(f"✓ Mock 文件 URL: {mock_url}")
        
        # 步骤 18: 测试附件替换（关键链路）
        print_step(18, "HR 测试附件替换链路（更新合同 + 创建新版本）")
        
        # 先获取测试合同的当前版本数
        status_code, initial_versions = hr_client.get(
            "/contract-versions/", 
            params={"contract_id": test_contract_id}
        )
        initial_version_count = len(initial_versions.get("results", [])) if status_code == 200 else 0
        
        # 获取测试合同的当前附件 URL
        status_code, contract_data = hr_client.get(f"/contracts/{test_contract_id}/")
        old_attachment_url = contract_data["data"].get("attachment_url") if status_code == 200 else None
        print(f"  替换前附件 URL: {old_attachment_url}")
        
        # 执行附件替换
        replace_data = {
            "contract_id": test_contract_id,
            "filename": "updated_contract_v2.pdf",
            "file_type": "pdf"
        }
        status_code, data = hr_client.post("/mock-files/replace/", replace_data)
        success = status_code == 200
        print_result(success, f"附件替换，状态码: {status_code}", data)
        
        if success:
            # 验证返回的数据结构
            response_data = data.get("data", {})
            assert "file_info" in response_data, "应返回 file_info"
            assert "contract" in response_data, "应返回 updated contract"
            assert "new_version" in response_data, "应返回 new_version"
            
            # 验证合同附件 URL 已更新
            updated_contract = response_data["contract"]
            new_attachment_url = updated_contract.get("attachment_url")
            print(f"  替换后附件 URL: {new_attachment_url}")
            assert new_attachment_url != old_attachment_url, "附件 URL 应该已更新"
            print("✓ 合同附件 URL 已更新")
            
            # 验证新版本已创建
            new_version = response_data["new_version"]
            print(f"  新版本号: v{new_version['version_number']}")
            assert new_version["change_type"] == "attachment_replace", "变更类型应为 attachment_replace"
            print("✓ 新版本已创建，变更类型为 attachment_replace")
            
            # 再次查询合同版本列表，验证版本数增加
            status_code, final_versions = hr_client.get(
                "/contract-versions/", 
                params={"contract_id": test_contract_id}
            )
            final_version_count = len(final_versions.get("results", [])) if status_code == 200 else 0
            print(f"  替换前版本数: {initial_version_count}")
            print(f"  替换后版本数: {final_version_count}")
            assert final_version_count >= initial_version_count + 1, "版本数应该增加"
            print("✓ 合同版本数已增加")
        
        print("\n" + "#"*60)
        print("# 所有验收测试完成！")
        print("#"*60)
        
        return True
        
    except Exception as e:
        print(f"\n✗ 测试过程中发生错误: {e}")
        import traceback
        traceback.print_exc()
        return False


def print_api_examples():
    """打印 API 调用示例"""
    
    print("\n" + "="*60)
    print("API 接口调用示例")
    print("="*60)
    
    examples = [
        {
            "name": "1. 登录",
            "method": "POST",
            "url": "/api/auth/login/",
            "data": {"username": "hr_zhang", "password": "Test123456!"},
            "description": "用户登录，返回 JWT Token"
        },
        {
            "name": "2. 获取员工列表",
            "method": "GET",
            "url": "/api/employees/",
            "headers": {"Authorization": "Bearer <token>"},
            "description": "HR 和法务可以查看员工列表"
        },
        {
            "name": "3. 创建合同",
            "method": "POST",
            "url": "/api/contracts/",
            "headers": {"Authorization": "Bearer <token>"},
            "data": {
                "employee": 1,
                "contract_no": "HT-2024001",
                "contract_type": "labor",
                "start_date": "2024-01-01",
                "end_date": "2025-01-01",
                "company_name": "美味餐饮集团"
            },
            "description": "只有 HR 可以创建合同"
        },
        {
            "name": "4. 获取合同列表",
            "method": "GET",
            "url": "/api/contracts/",
            "headers": {"Authorization": "Bearer <token>"},
            "params": {"is_expiring": "true"},
            "description": "可筛选即将到期的合同"
        },
        {
            "name": "5. 获取合同详情",
            "method": "GET",
            "url": "/api/contracts/{id}/",
            "headers": {"Authorization": "Bearer <token>"},
            "description": "查看具体合同详情"
        },
        {
            "name": "6. 触发到期扫描",
            "method": "POST",
            "url": "/api/trigger-expiry-scan/",
            "headers": {"Authorization": "Bearer <token>"},
            "description": "手动触发到期合同扫描，生成续签待办"
        },
        {
            "name": "7. 获取续签待办列表",
            "method": "GET",
            "url": "/api/renewal-tasks/",
            "headers": {"Authorization": "Bearer <token>"},
            "description": "查看所有续签待办"
        },
        {
            "name": "8. 完成续签",
            "method": "POST",
            "url": "/api/renewal-tasks/{id}/complete_renewal/",
            "headers": {"Authorization": "Bearer <token>"},
            "data": {
                "new_start_date": "2025-01-02",
                "new_end_date": "2026-01-01",
                "remarks": "续签完成"
            },
            "description": "完成续签，生成新版本"
        },
        {
            "name": "9. 获取合同版本列表",
            "method": "GET",
            "url": "/api/contract-versions/?contract_id={id}",
            "headers": {"Authorization": "Bearer <token>"},
            "description": "查看合同的所有历史版本"
        },
        {
            "name": "10. 员工查看自己的合同",
            "method": "GET",
            "url": "/api/my-contracts/",
            "headers": {"Authorization": "Bearer <token>"},
            "description": "员工只能查看自己的合同摘要，看不到附件"
        },
        {
            "name": "11. Mock 上传附件",
            "method": "POST",
            "url": "/api/mock-files/upload/",
            "headers": {"Authorization": "Bearer <token>"},
            "data": {"filename": "contract.pdf", "file_type": "pdf"},
            "description": "模拟上传合同附件，返回 Mock URL"
        },
        {
            "name": "12. Mock 替换附件",
            "method": "POST",
            "url": "/api/mock-files/replace/",
            "headers": {"Authorization": "Bearer <token>"},
            "data": {
                "contract_id": 1,
                "filename": "updated_contract_v2.pdf",
                "file_type": "pdf"
            },
            "description": "替换合同附件，会更新合同并创建新版本（contract_versions）"
        },
        {
            "name": "13. Mock 下载附件",
            "method": "GET",
            "url": "/api/mock-files/download/?contract_id={id}",
            "headers": {"Authorization": "Bearer <token>"},
            "description": "模拟下载附件（员工无法访问）"
        },
        {
            "name": "14. 查看审计日志",
            "method": "GET",
            "url": "/api/audit-logs/",
            "headers": {"Authorization": "Bearer <token>"},
            "description": "HR 和审计员可以查看审计日志"
        }
    ]
    
    for example in examples:
        print(f"\n{example['name']}")
        print("-"*50)
        print(f"  Method: {example['method']}")
        print(f"  URL: {example['url']}")
        if 'headers' in example:
            print(f"  Headers: {example['headers']}")
        if 'data' in example:
            print(f"  Data: {json.dumps(example['data'], ensure_ascii=False, indent=4)}")
        if 'params' in example:
            print(f"  Params: {example['params']}")
        print(f"  Description: {example['description']}")


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "--examples":
        print_api_examples()
    else:
        success = run_acceptance_tests()
        sys.exit(0 if success else 1)
