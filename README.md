# 员工合同与续签到期预警系统（MVP）

## 项目简介

本系统是为连锁餐饮集团 HR 合同专员设计的员工合同管理 MVP 后端系统，实现了"录入员工合同 -> 每次查询生成到期提醒 -> 续签生成新版本"的完整闭环。

### 核心特性

- **6 张数据表**：users、employees、contracts、contract_versions、renewal_tasks、audit_logs
- **4 种角色权限**：contract_hr（合同专员）、legal_viewer（法务查看）、employee（员工）、auditor（审计员）
- **合同版本留痕**：续签、主体变更或附件替换都创建新版本，不物理删除旧版本
- **到期预警**：到期前 30 天生成续签待办，可通过接口手动触发扫描
- **Mock 服务**：文件上传、短信、邮件、电子签约全部使用 Mock Provider

---

## 技术栈

- **后端框架**：Python + Django 4.2 + Django REST Framework
- **数据库**：PostgreSQL 15
- **认证方式**：JWT (djangorestframework-simplejwt)
- **容器化**：单 Dockerfile 启动（含 PostgreSQL 服务）

---

## 快速启动

### Docker 单容器启动（推荐）

1. **构建镜像**
```bash
docker build -t employee-contract-renewal-alert-system .
```

2. **启动服务**
```bash
docker run -d -p 18024:8000 --name docker-question-024 employee-contract-renewal-alert-system
```

> 服务启动后会自动执行：
> - 启动镜像内 PostgreSQL
> - 创建 `contract_system` 数据库
> - 数据库迁移
> - 初始化测试数据
> - 启动 Web 服务

镜像内已经安装 PostgreSQL，不需要额外启动数据库容器，也不需要 docker compose。

### 访问地址

- **服务地址**：http://127.0.0.1:18024
- **API 接口**：http://127.0.0.1:18024/api/

---

## 测试账号

系统初始化后会创建以下测试账号：

| 角色 | 用户名 | 密码 | 说明 |
|------|--------|------|------|
| 合同专员 | hr_zhang | Test123456! | 可管理合同、员工、续签待办 |
| 法务查看 | legal_li | Test123456! | 可查看合同，不可修改 |
| 员工（王小明） | emp_wang | Test123456! | 只能查看自己的合同摘要 |
| 员工（赵小红） | emp_zhao | Test123456! | 只能查看自己的合同摘要 |
| 审计员 | auditor_chen | Test123456! | 可查看审计日志 |

---

## API 接口列表

### 1. 认证相关

| 方法 | 接口 | 说明 | 权限 |
|------|------|------|------|
| POST | /api/auth/login/ | 用户登录 | 公开 |
| POST | /api/auth/logout/ | 用户登出 | 已登录 |
| POST | /api/token/ | 获取 JWT Token | 公开 |
| POST | /api/token/refresh/ | 刷新 Token | 已登录 |

### 2. 员工管理

| 方法 | 接口 | 说明 | 权限 |
|------|------|------|------|
| GET | /api/employees/ | 获取员工列表 | contract_hr, legal_viewer |
| GET | /api/employees/{id}/ | 获取员工详情 | contract_hr, legal_viewer |

### 3. 合同管理

| 方法 | 接口 | 说明 | 权限 |
|------|------|------|------|
| GET | /api/contracts/ | 获取合同列表 | contract_hr, legal_viewer |
| POST | /api/contracts/ | 创建合同 | contract_hr |
| GET | /api/contracts/{id}/ | 获取合同详情 | contract_hr, legal_viewer |
| PUT | /api/contracts/{id}/ | 更新合同 | contract_hr |
| PATCH | /api/contracts/{id}/ | 部分更新合同 | contract_hr |

**筛选参数**：
- `is_expiring=true` - 仅显示即将到期的合同
- `contract_type=labor|internship` - 按合同类型筛选
- `status=active|expired|...` - 按状态筛选

### 4. 续签待办

| 方法 | 接口 | 说明 | 权限 |
|------|------|------|------|
| GET | /api/renewal-tasks/ | 获取续签待办列表 | contract_hr, legal_viewer |
| GET | /api/renewal-tasks/{id}/ | 获取续签待办详情 | contract_hr, legal_viewer |
| POST | /api/renewal-tasks/{id}/complete_renewal/ | 完成续签 | contract_hr |

### 5. 合同版本

| 方法 | 接口 | 说明 | 权限 |
|------|------|------|------|
| GET | /api/contract-versions/ | 获取合同版本列表 | contract_hr, legal_viewer |
| GET | /api/contract-versions/{id}/ | 获取合同版本详情 | contract_hr, legal_viewer |

**筛选参数**：
- `contract_id={id}` - 按合同 ID 筛选

### 6. 到期扫描

| 方法 | 接口 | 说明 | 权限 |
|------|------|------|------|
| POST | /api/trigger-expiry-scan/ | 手动触发到期扫描 | contract_hr |

### 7. 员工查看自己的合同

| 方法 | 接口 | 说明 | 权限 |
|------|------|------|------|
| GET | /api/my-contracts/ | 查看自己的合同摘要 | employee |
| GET | /api/my-contracts/{id}/ | 查看自己的合同详情摘要 | employee |

### 8. Mock 文件上传

| 方法 | 接口 | 说明 | 权限 |
|------|------|------|------|
| POST | /api/mock-files/upload/ | 模拟上传附件 | contract_hr, legal_viewer |
| POST | /api/mock-files/replace/ | 模拟替换附件 | contract_hr, legal_viewer |
| GET | /api/mock-files/download/ | 模拟下载附件 | contract_hr, legal_viewer |

### 9. 审计日志

| 方法 | 接口 | 说明 | 权限 |
|------|------|------|------|
| GET | /api/audit-logs/ | 获取审计日志列表 | contract_hr, auditor |
| GET | /api/audit-logs/{id}/ | 获取审计日志详情 | contract_hr, auditor |

**筛选参数**：
- `action=login|create|view|...` - 按操作类型筛选
- `user_id={id}` - 按用户 ID 筛选
- `start_date=2024-01-01` - 按开始日期筛选
- `end_date=2024-12-31` - 按结束日期筛选

---

## API 调用示例

### 1. 登录获取 Token

```bash
curl -X POST http://127.0.0.1:18024/api/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{
    "username": "hr_zhang",
    "password": "Test123456!"
  }'
```

**响应示例**：
```json
{
  "success": true,
  "message": "登录成功",
  "data": {
    "access": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "refresh": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "user": {
      "id": 1,
      "username": "hr_zhang",
      "email": "hr_zhang@example.com",
      "role": "contract_hr",
      "role_display": "合同专员"
    }
  }
}
```

### 2. 创建合同

```bash
curl -X POST http://127.0.0.1:18024/api/contracts/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <your-access-token>" \
  -d '{
    "employee": 1,
    "contract_no": "HT-2024001",
    "contract_type": "labor",
    "start_date": "2024-01-01",
    "end_date": "2025-01-01",
    "company_name": "美味餐饮集团有限公司",
    "remarks": "首次签订劳动合同"
  }'
```

### 3. 触发到期扫描

```bash
curl -X POST http://127.0.0.1:18024/api/trigger-expiry-scan/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <your-access-token>"
```

### 4. 查看续签待办列表

```bash
curl -X GET "http://127.0.0.1:18024/api/renewal-tasks/?status=pending" \
  -H "Authorization: Bearer <your-access-token>"
```

---

## 验收测试

### 运行自动化测试

```bash
# 在容器内运行测试
docker exec docker-question-024 python tests/api_test.py
```

### 查看 API 示例

```bash
docker exec docker-question-024 python tests/api_test.py --examples
```

---

## 数据模型

### 数据表结构

#### 1. users（用户表）
| 字段 | 类型 | 说明 |
|------|------|------|
| id | bigint | 主键 |
| username | varchar | 用户名 |
| password | varchar | 密码 |
| email | varchar | 邮箱 |
| role | varchar | 角色 |
| is_active | boolean | 是否激活 |
| created_at | datetime | 创建时间 |
| updated_at | datetime | 更新时间 |

#### 2. employees（员工表）
| 字段 | 类型 | 说明 |
|------|------|------|
| id | bigint | 主键 |
| user_id | bigint | 关联用户 |
| employee_id | varchar | 工号 |
| name | varchar | 姓名 |
| gender | varchar | 性别 |
| department | varchar | 部门 |
| position | varchar | 职位 |
| phone | varchar | 电话 |
| email | varchar | 邮箱 |
| entry_date | date | 入职日期 |
| is_active | boolean | 在职状态 |

#### 3. contracts（合同表）
| 字段 | 类型 | 说明 |
|------|------|------|
| id | bigint | 主键 |
| employee_id | bigint | 关联员工 |
| contract_no | varchar | 合同编号 |
| contract_type | varchar | 合同类型 |
| status | varchar | 状态 |
| start_date | date | 开始日期 |
| end_date | date | 结束日期 |
| attachment_url | varchar | 附件 URL |
| company_name | varchar | 公司名称 |
| remarks | text | 备注 |
| created_by | bigint | 创建人 |

**合同类型**：
- `labor` - 劳动合同
- `internship` - 实习协议

**合同状态**：
- `draft` - 草稿
- `active` - 生效中
- `expired` - 已到期
- `terminated` - 已终止
- `renewed` - 已续签

#### 4. contract_versions（合同版本表）
| 字段 | 类型 | 说明 |
|------|------|------|
| id | bigint | 主键 |
| contract_id | bigint | 关联合同 |
| version_number | varchar | 版本号 |
| change_type | varchar | 变更类型 |
| change_reason | text | 变更原因 |
| contract_type | varchar | 合同类型 |
| start_date | date | 开始日期 |
| end_date | date | 结束日期 |
| attachment_url | varchar | 附件 URL |
| company_name | varchar | 公司名称 |
| remarks | text | 备注 |
| created_by | bigint | 创建人 |

**变更类型**：
- `create` - 创建
- `renewal` - 续签
- `subject_change` - 主体变更
- `attachment_replace` - 附件替换
- `info_update` - 信息更新

#### 5. renewal_tasks（续签待办表）
| 字段 | 类型 | 说明 |
|------|------|------|
| id | bigint | 主键 |
| contract_id | bigint | 关联合同 |
| task_no | varchar | 待办编号 |
| status | varchar | 状态 |
| expiry_date | date | 到期日期 |
| reminder_days | integer | 提前提醒天数 |
| assigned_to | bigint | 指派人 |
| completed_at | datetime | 完成时间 |
| completed_by | bigint | 完成人 |
| remarks | text | 备注 |

**待办状态**：
- `pending` - 待处理
- `in_progress` - 处理中
- `completed` - 已完成
- `cancelled` - 已取消

#### 6. audit_logs（审计日志表）
| 字段 | 类型 | 说明 |
|------|------|------|
| id | bigint | 主键 |
| user_id | bigint | 操作用户 |
| action | varchar | 操作类型 |
| object_type | varchar | 对象类型 |
| object_id | bigint | 对象 ID |
| object_name | varchar | 对象名称 |
| details | text | 操作详情 |
| ip_address | varchar | IP 地址 |
| user_agent | varchar | 用户代理 |
| success | boolean | 是否成功 |
| error_message | text | 错误信息 |
| created_at | datetime | 操作时间 |

**操作类型**：
- `login` - 登录
- `logout` - 登出
- `create` - 创建
- `update` - 更新
- `view` - 查看
- `delete` - 删除
- `upload` - 上传
- `download` - 下载
- `renewal` - 续签
- `scan` - 扫描
- `complete_task` - 完成待办

---

## 角色权限说明

| 角色 | 权限说明 |
|------|----------|
| **contract_hr**（合同专员） | - 员工列表/详情<br>- 合同 CRUD<br>- 创建合同<br>- 触发到期扫描<br>- 续签待办管理<br>- 完成续签<br>- 合同版本查看<br>- 审计日志查看<br>- 附件上传/下载 |
| **legal_viewer**（法务查看） | - 员工列表/详情<br>- 合同列表/详情（只读）<br>- 合同版本查看<br>- 附件下载<br>- **不可创建/修改合同** |
| **employee**（员工） | - 查看自己的合同摘要<br>- **不可查看附件**<br>- **不可查看他人合同** |
| **auditor**（审计员） | - 审计日志查看 |

---

## 注意事项

1. **Mock 服务**：文件上传、短信、邮件、电子签约都是 Mock 实现，实际使用时需要替换为真实服务
2. **提醒规则**：固定为到期前 30 天生成待办，如需修改可调整 `CONTRACT_EXPIRY_REMINDER_DAYS` 配置
3. **JWT 过期时间**：默认 Access Token 24 小时过期，Refresh Token 7 天过期
4. **生产环境**：部署到生产环境时请修改 `SECRET_KEY`、数据库密码等敏感配置

---

## 许可证

本项目仅供学习和演示使用。
