# 🔑 SSH 连接 GitHub 配置指南

## 第1步：生成 SSH 密钥

在终端中执行（替换为你的邮箱）：

```bash
ssh-keygen -t ed25519 -C "sam1990301539@qq.com"
```

然后连按3次回车（默认路径+不设密码）：
```
Enter file in which to save the key (~/.ssh/id_ed25519): [回车]
Enter passphrase (empty for no passphrase): [回车]
Enter same passphrase again: [回车]
```

## 第2步：查看公钥并复制

```bash
cat ~/.ssh/id_ed25519.pub
```

复制输出的全部内容（以 `ssh-ed25519` 开头的那一行）。

## 第3步：添加到 GitHub

1. 打开浏览器 → https://github.com/settings/keys
2. 点击 **New SSH key**
3. Title 填：`MacBook`
4. Key 粘贴刚才复制的公钥
5. 点击 **Add SSH key**

## 第4步：测试连接

```bash
ssh -T git@github.com
```

看到 `Hi rym1e! You've been authenticated` 就成功了。

## 第5步：切换远程为 SSH 地址

```bash
cd /Users/ryme/PycharmProjects/RK3588-ELF2-main

# 切换 origin (你的 fork) 为 SSH
git remote set-url origin git@github.com:rym1e/RK3588-ELF2.git

# 切换 upstream (作者仓库) 为 SSH
git remote set-url upstream git@github.com:Peanut03/RK3588-ELF2.git

# 验证
git remote -v
```

## 第6步：推送

```bash
# 推送 main 和 study 分支
git push origin main study --set-upstream
```

## 第7步：创建 PR

推送成功后，打开浏览器：
https://github.com/rym1e/RK3588-ELF2/compare/main...study

或者直接访问你的 fork 页面，GitHub 会自动提示 "Compare & pull request"。

---

## 完整一键命令（复制到终端执行）

```bash
# 1. 生成密钥
ssh-keygen -t ed25519 -C "your_email@example.com"

# 2. 复制公钥（Mac 自动复制到剪贴板）
pbcopy < ~/.ssh/id_ed25519.pub
echo "✅ 公钥已复制到剪贴板，去 https://github.com/settings/keys 粘贴"

# 3. 添加完公钥后测试
ssh -T git@github.com

# 4. 切换远程地址
cd /Users/ryme/PycharmProjects/RK3588-ELF2-main
git remote set-url origin git@github.com:rym1e/RK3588-ELF2.git
git remote set-url upstream git@github.com:Peanut03/RK3588-ELF2.git

# 5. 推送
git push origin main study --set-upstream
```
