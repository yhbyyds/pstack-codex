# Build and test / 构建与验收

Use a clean checkout on Windows x64, a short local path and CPython 3.12 or newer. No pip dependencies are needed for the build. Run commands from the repository root. The build refuses to replace an existing dist directory. Move it elsewhere before a second build.

~~~powershell
py -3.12 -I -S -B tests/test_release.py
py -3.12 -I -S -B scripts/build.py --fetch
py -3.12 -B tests/accept.py
~~~

The build downloads only the three pinned files in [vendor.lock.json](../scripts/vendor.lock.json). To build offline, verify the pinned files separately, put them in a local cache named exactly **python314.zip**, **yaml.zip** and **node.exe**, then replace the second command with:

~~~powershell
py -3.12 -I -S -B scripts/build.py --cache C:\BuildCache\PStack
~~~

All runtime files must match their SHA-256 values. The [payload list](../scripts/payload.txt) selects the files to ship. The generated dist/PStack directory contains the launchers and their runtime. The ZIP and checksum sit next to that directory. Do not commit dist, runtime binaries or test homes.

## Additional local checks

~~~powershell
py -3.12 -B tests/native.py
$node = (Resolve-Path 'dist/PStack/payload/pstack-codex/rt/node/node.exe').Path
Push-Location 'skills/pstack-codex/poteto-mode/scripts/watch-pr'
try {
  & $node --disable-warning=ExperimentalWarning --test cli.test.ts github.test.ts policy.test.ts
} finally { Pop-Location }
~~~

The optional native check needs codex.exe available on PATH. It uses the real app-server, an ephemeral thread, a loopback-only model fixture, and temporary homes. It validates the three known command hooks and grants only those exact hashes inside the disposable test home. No trust or developer configuration is changed in the real home. This is not a desktop GUI or cloud-model benchmark.

The acceptance suite runs the actual batch files against disposable Windows profiles. It covers repeated installs, conflicts, memory recall, rule changes, skill changes, Stop deduplication, Python and Node verification, uninstall and preservation of unrelated changes. Do not disable Python assertions. Review tests before running; they execute code.

## 中文速查

在独立短路径使用 Python 3.12 及以上版本运行上面的命令。首次构建可用 --fetch 获取固定哈希的三个依赖；已有缓存时使用 --cache。dist 下的 ZIP 和校验文件是分发物，不能直接运行源码目录里的安装入口。运行测试不需要你的实际项目、对话或密钥。原生宿主测试使用本地固定响应，不代表真实模型完成了复杂任务。
