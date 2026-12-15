# Git 提交包含密钥导致 Push 受阻的处理指南

当 GitHub 或其他代码托管平台检测到提交历史中包含密钥时，即使已经在后续提交中删除密钥，Push 仍可能被阻止。原因是密钥依然保存在之前的 Git commit 历史中。

## 第一步：立即撤销或轮换密钥

只要密钥曾经进入 Git 提交，就应当视为已经泄露。首先登录密钥所属的平台，撤销旧密钥并生成新密钥。

不要仅通过 GitHub 提供的 “Allow secret” 功能绕过检查，除非能够确定检测结果是误报。

## 第二步：确认密钥出现在哪个提交中

查看当前状态和最近的提交：

```powershell
git status
git log --oneline -10
```

Push 拦截信息通常会给出 commit ID、文件路径和行号。记录这些信息即可，不要复制或分享真实密钥。

## 情况一：密钥只存在于最近一次尚未 Push 的提交

先从文件中删除密钥，然后重新暂存并覆盖最近一次提交：

```powershell
git add .
git commit --amend --no-edit
git push
```

`git commit --amend` 会替换原提交，使包含密钥的旧提交不再处于当前分支历史中。

## 情况二：密钥存在于最近多个尚未 Push 的提交

假设需要重做最近 3 个提交：

```powershell
git reset --soft HEAD~3
git commit -m "重新提交已清理敏感信息的代码"
git push
```

`--soft` 会撤销这些 commit，但保留文件改动和暂存内容。执行前应通过 `git log` 确认提交数量，避免重做错误的提交。

如果需要保留原有的多个提交结构，可以改用交互式 rebase：

```powershell
git rebase -i HEAD~3
```

将包含密钥的提交标记为 `edit`，清理文件后依次执行：

```powershell
git add .
git commit --amend --no-edit
git rebase --continue
```

## 情况三：含密钥的提交已经 Push，或位于较早的历史中

这种情况需要重写仓库历史。建议操作前先创建备份分支，并通知其他协作者。

如果需要从所有历史中彻底删除某个文件，可使用 `git filter-repo`：

```powershell
git filter-repo --path "相对于仓库根目录的文件路径" --invert-paths
git push --force-with-lease --all
git push --force-with-lease --tags
```

以上命令会从整个 Git 历史中删除该文件。如果文件仍然需要保留，应先备份不含密钥的版本，完成历史清理后再重新添加。

如果只需替换密钥文本而不删除整个文件，应使用 `git filter-repo --replace-text`。替换规则文件中不要提交真实密钥，也不要将其发送给他人。

重写已经共享的历史会改变 commit ID。其他协作者需要重新拉取或重新克隆仓库，因此执行前必须做好协调。

## 防止密钥再次被提交

将密钥保存到环境变量或本地配置文件中，不要直接写入源码。可在 `.gitignore` 中添加：

```gitignore
.env
.env.local
.env.*.local
*.pem
```

如果文件已经被 Git 跟踪，仅修改 `.gitignore` 不会生效。需要停止跟踪该文件：

```powershell
git rm --cached .env
git commit -m "停止跟踪本地环境配置"
```

可以提交一份不含真实值的示例配置：

```dotenv
# .env.example
API_KEY=your_api_key_here
```

## 最后检查

确认源码和当前提交中不再包含密钥后，再次 Push：

```powershell
git status
git show --stat --oneline HEAD
git push
```

如果仍被拦截，请根据平台报错中的 commit ID 和文件路径继续清理对应历史。不要在 Issue、聊天记录或日志中粘贴真实密钥。
