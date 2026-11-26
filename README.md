# 百度指数区域研究采集器

用于课程研究的小规模、顺序采集工具。采集的是关键词搜索关注度，不是独立用户数或 AI 普及率。2026-11-26验证状态：3项解析测试通过；匿名实测返回百度状态10000（需要登录），尚未完成登录后的端到端采集。没有把模拟数据当成采集结果。

## 安装与运行

Python 3.10+，建议在虚拟环境中运行：

```console
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python collect.py --help
```

推荐交互式登录（需要本机安装 Microsoft Edge）：

```console
python -m pip install -r requirements-browser.txt
python browser_login.py --keyword DeepSeek --provinces 北京 广东 --start 2026-11-19 --end 2026-11-25
```

会打开独立 Edge 窗口，请在百度官方页面完成登录。脚本只读取适用于百度指数的会话 Cookie，并仅在内存中交给采集进程；不保存浏览器个人资料、不读取已有浏览器的密码或 Cookie 数据库。登录后自动尝试采集，验证码需要用户自行完成。10分钟未登录则退出。

替代方式：在百度官方页面登录后，将自己的会话 Cookie 仅保存到本机 `.secrets/baidu.cookie`（单行 Cookie 请求头值，不含 `Cookie:` 前缀），不要发到聊天、Issue 或公开仓库。

```console
.venv\Scripts\python collect.py --cookie-file .secrets/baidu.cookie --keyword DeepSeek --provinces 北京 广东 --start 2026-11-19 --end 2026-11-25
```

也可通过当前进程环境变量 `BAIDU_COOKIE` 提供会话。程序只向百度指数域名发送会话，不输出 Cookie 或服务器原始错误信息。

默认每个省查询一个关键词、最多31天；省际查询间隔10秒。遇到登录失效、验证码、限流或接口错误立即停止，不自动重试、不轮换账号、不绕过付费权限。接口可能变化，安装成功不代表数据可获取。请遵循平台使用条件和账号访问权限。

## 输出

`data/` 下生成 UTF-8 BOM CSV 和元数据 JSON。字段：province、keyword、date、device（all/pc/wise）、search_index、missing。空值保留为空，不补零；日期覆盖不完整时拒绝导出。all 是整体指标，不再与 pc、wise 相加。

每次运行使用独立目录，已完成省份不因后续错误丢失。真实数据、会话、日志、HAR 均被 Git 忽略。首次采集后需与网页抽样核对数值再扩大范围。月均值只对实际有效观测计算，同时报告缺失天数。

## 无凭据诊断与测试

```console
python collect.py --anonymous-probe --provinces 北京
python -m unittest discover -s tests -v
```

匿名诊断仅发送一次请求并报告状态，不伪造数据。测试使用人工构造的编码序列，不是百度观测。

## 技术来源

使用 MIT 许可的 [Qdata](https://github.com/longxiaofei/spider-BaiduIndex) SDK 的请求签名、地区映射与数据解码函数（PyPI固定版本0.3.0）。没有使用其将缺失值填零的结果格式化函数。本工具为非官方客户端，不保证接口持续有效。

公开仓库仅发布代码与说明，数据再分发需单独确认来源条件。
