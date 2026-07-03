# 智愿App后端服务 - 启动说明

## 🚀 快速启动

### 方法一：双击启动（推荐）
1. 打开 `zhiyuan-backend` 文件夹
2. **双击** `start_server.bat`
3. 等待依赖安装完成（首次运行）
4. 服务器自动启动

### 方法二：命令行启动
```bash
cd D:\ai\vibecoding\makeApp\zhiyuan-backend
.\start_server.bat
```

## 📋 启动脚本功能

`start_server.bat` 会自动完成以下操作：

1. ✅ **检查Python环境** - 使用WorkBuddy管理的Python 3.13.12
2. ✅ **创建虚拟环境** - 在 `venv/` 目录创建隔离环境
3. ✅ **安装依赖** - 自动安装 `requirements.txt` 中的所有包
4. ✅ **检查端口** - 检测8000端口是否被占用，自动清理
5. ✅ **启动服务器** - 启动FastAPI服务器，支持热重载

## 🌐 访问地址

启动成功后，可通过以下地址访问：

- **API服务**: http://localhost:8000
- **API文档**: http://localhost:8000/docs (Swagger UI)
- **健康检查**: http://localhost:8000/health

## 🛑 停止服务器

### 方法一：关闭窗口
直接关闭 `start_server.bat` 打开的命令行窗口

### 方法二：使用停止脚本
双击 `stop_server.bat` 停止服务

### 方法三：Ctrl+C
在服务器运行窗口按 `Ctrl+C` 停止

## 📁 目录结构

```
zhiyuan-backend/
├── start_server.bat      # 启动脚本（双击运行）
├── stop_server.bat       # 停止脚本
├── requirements.txt      # Python依赖列表
├── app/                  # 应用代码
│   ├── main.py          # 入口文件
│   ├── api/             # API路由
│   ├── core/            # 核心配置
│   └── schemas/         # 数据模型
└── venv/                # 虚拟环境（自动创建）
```

## ⚠️ 常见问题

### 1. 提示"未找到Python"
**原因**: WorkBuddy未安装或Python路径不对

**解决**:
- 确认WorkBuddy已安装
- 或修改 `start_server.bat` 第12行的Python路径

### 2. 提示"端口8000已被占用"
**原因**: 其他程序占用了8000端口

**解决**:
- 脚本会自动尝试关闭占用进程
- 或手动修改 `app/main.py` 中的端口号

### 3. 依赖安装失败
**原因**: 网络问题或权限不足

**解决**:
```bash
# 手动安装
cd D:\ai\vibecoding\makeApp\zhiyuan-backend
venv\Scripts\pip.exe install -r requirements.txt
```

### 4. 中文显示乱码
**原因**: Windows命令行编码问题

**解决**:
- 脚本已设置UTF-8编码（chcp 65001）
- 建议使用Windows Terminal

## 🔧 开发模式

服务器启动时使用 `--reload` 参数，支持热重载：
- 修改代码后，服务器自动重启
- 无需手动停止/启动

## 📝 查看日志

服务器运行时的日志会实时显示在命令行窗口：
- 请求日志：每个API请求的访问记录
- 错误日志：异常和错误信息
- 启动日志：服务器启动过程中的信息

## 🔗 前端集成

确保前端配置的后端地址为：
```typescript
// zhiyuan-app/.env.development
VITE_API_BASE_URL=http://localhost:8000
```

## 📞 技术支持

如遇到问题，请检查：
1. Python版本是否为3.13.12
2. 端口8000是否被防火墙阻止
3. 虚拟环境是否创建成功
4. 依赖是否完整安装

---

**提示**: 首次启动需要安装依赖，可能需要3-5分钟，请耐心等待。
