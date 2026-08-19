# 夜班班次 · 服务端每日推送

把「计算班次 + 推送到微信」放到一台**永远在线**的服务器 / Serverless 上，用定时任务每天中午触发。
这样和你本机是否开机、是否在线**完全无关**。

推送通道：PushPlus（消息发到你个人微信的「服务通知」）。
规则：每月 1/11/21 号为切换节点，上下半夜轮换；锚点 2026-08（8月1号=上半夜）。

---

## 方式一：GitHub Actions（推荐，免费、无需自建服务器）

GitHub 的服务器 7×24 跑，完全不依赖你的电脑。

1. 把这个 `push-deploy` 目录初始化为一个 **私有** Git 仓库并推到 GitHub：
   ```bash
   cd push-deploy
   git init
   git add .
   git commit -m "night shift pusher"
   git branch -M main
   git remote add origin git@github.com:<你的用户名>/night-shift-pusher.git
   git push -u origin main
   ```
2. 在仓库 **Settings → Secrets and variables → Actions → New repository secret**：
   - Name: `PUSHPLUS_TOKEN`
   - Value: 你的 PushPlus 令牌
3. 推送后 Actions 会按 `0 4 * * *`（UTC，即北京中午 12:00）每天自动运行。
4. 想立刻验证？进仓库 **Actions** 标签，选该 workflow，点 **Run workflow** 手动跑一次。

> 注：GitHub Actions 对私有仓库有免费额度，每天 1 次完全够用。

---

## 方式二：自有服务器 / VPS（crontab）

适合你已经有了一台常驻 Linux 服务器。

1. 把本目录上传到服务器，例如 `/opt/night-shift/`。
2. 把令牌写进环境变量（不要写进代码）：
   ```bash
   echo 'export PUSHPLUS_TOKEN=你的TOKEN' >> ~/.bashrc
   source ~/.bashrc
   ```
3. 先本地验证一次（只打印不发）：
   ```bash
   python3 push_shift.py --dry-run
   ```
4. 加入定时任务，每天中午 12:00（服务器时区设为 Asia/Shanghai 时）：
   ```bash
   crontab -e
   # 添加下面一行：
   0 12 * * *  cd /opt/night-shift && /usr/bin/python3 push_shift.py >> /var/log/night-shift.log 2>&1
   ```
   若服务器时区是 UTC，则改成 `0 4 * * *`。

---

## 本地验证（不发请求）

```bash
python3 push_shift.py --dry-run
```

会打印今天日期、标题和内容，确认班次计算正确后再部署。

---

## 与原 WorkBuddy 自动化的关系

之前在 WorkBuddy 里建的「每天中午推送」自动化是**本地/运行时绑定**的，本机不在线就不会发。
改用本服务端方案后，建议**停用或删除**那个 WorkBuddy 自动化，避免重复推送。

网页查看器（`night-shift-reminder/index.html`）仍可单独部署到静态托管（如 CloudStudio），
方便手机随时查看当天班次与日历，但**真正的定时推送由本目录的服务端任务负责**。
