# 百度指数区域研究采集器

用于课程项目的小规模顺序采集。**搜索指数衡量搜索关注度，不等于用户数或 AI 普及率。**

## Windows 一键安装依赖并启动

前提：Python 3.10+（加入 PATH）、Microsoft Edge、可用网络。无须 Git 或管理员权限。

1. 点击 **Code → Download ZIP**，解压。
2. 双击 **start.cmd**。
3. 自动创建隔离环境、安装依赖、运行测试，随后打开独立 Edge 窗口。
4. 在这个窗口的百度官网自行登录；验证码由本人完成。
5. 默认采集 **deepseek / 北京、广东、浙江 / 官网默认近30天** 的搜索指数概览，保存至 `data/时间戳/overview.csv` 和 `metadata.json`。

这是“一键安装项目依赖”，不会静默安装 Python 或修改系统执行策略。独立窗口与 Codex 侧边浏览器不共享登录态，须在脚本窗口登录。会话仅留内存，不保存密码、Cookie 或浏览器个人资料。

```console
start.cmd --install-only
start.cmd --keyword ChatGPT --provinces 北京 上海 广东
```

## 两种采集模式

### 默认：网页概览表格

`overview.py` 读取登录后可见的“搜索指数概览”。每省使用新页面；普通省份选择后还要点击“所有城市”，直辖市直接应用。程序等待地区请求完成和表格稳定，避免沿用上一省数据。实际起止日期取自官网显示。

输出：省份、关键词、起止日期、整体日均值、移动日均值、同比、环比、采集时间。百分比保留官网字符串，例如 `-18%`；缺失均值会停止，不补零。整体包含移动，不能相加。

该模式是**一个时段一省一行**，不提供逐日序列。默认跟随官网时间窗口，暂不支持自定义日期。

### 可选：逐日接口（实验性）

```console
start.cmd --daily-api --keyword DeepSeek --provinces 北京 广东 --start 2026-11-19 --end 2026-11-25
```

`collect.py` 使用 Qdata 签名与解码。单次最多31天，每省间隔10秒，不自动重试。接口拒绝、登录失效、验证或权限限制时停止；已成功输出保留。字段为 `province, keyword, date, device, search_index, missing`，设备为 all/pc/wise。缺失和零保持区别，校验返回日期与序列长度。

也可通过本地 `BAIDU_COOKIE` 环境变量或 `--cookie-file .secrets/baidu.cookie` 提供本人会话。不把 Cookie 放在命令参数值、聊天、Issue 或仓库。程序只向百度指数域名发送会话，不打印原始错误响应。

## 验证状态（2026-11-26）

- 已在登录后的百度网页操作地区筛选，取得全国、北京、广东、浙江的真实概览；表格文本通过本仓库解析函数导出本地 CSV。
- 样本时间：2026-10-27 至 2026-11-25。北京整体日均 27,797、移动日均 6,025。
- 7 项解析测试通过；一键依赖安装与测试入口通过。
- **以上网页样本由 Codex 浏览器工具采集，不代表独立 Python 浏览器流程通过。独立 Edge 自动采集仍待登录后的端到端验证。**
- 逐日接口匿名实测返回百度状态10000（需登录）；登录后的逐日接口尚未验证成功。没有将模拟数据冒充观测。

## 手动安装与测试

```console
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements-browser.txt
.venv\Scripts\python -m unittest discover -s tests -v
.venv\Scripts\python browser_login.py --keyword deepseek --provinces 北京 广东
```

接口诊断：`python collect.py --anonymous-probe --provinces 北京`。只发一次请求，报告访问状态，不生成假数据。

## 研究使用

省份比较须统一关键词、日期和设备口径。全国值不能当作一个省加入回归。指数经过平台加权，不能解释为实际搜索次数；人口标准化只能形成自定义相对关注指标，不能转为 AI 用户占比。聚合数据不能推断女性或各年龄人群采用率。

`data/`、会话、日志和 HAR 默认被 Git 忽略。遵守验证码、付费限制及账号访问边界，不提供绕过功能。网站和非官方接口变化可能导致停止。

## 技术来源与许可

本项目代码采用 MIT 许可。依赖 [Qdata](https://github.com/longxiaofei/spider-BaiduIndex)（MIT，PyPI `qdata==0.3.0`）的签名、地区映射和解码，没有使用其缺失填零的格式化函数。浏览器使用 `playwright==1.56.0` 和本机 Edge。本工具为非官方客户端。
