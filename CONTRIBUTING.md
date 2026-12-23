# Contributing · 参与贡献

Project contact · 项目联系人 [@325146](https://github.com/325146)

请用最小可复现样例说明问题，附 Python 版本、命令、预期名次和实际名次。请勿粘贴真实用户日志、密钥或内部文档。新标注请说明每篇文档的相关性依据。

For a ranking change, include a small regression test and compare per-query results before and after. Explain any trade-off, including queries that got worse. Keep the runtime dependency-free.

```sh
python -m unittest discover -s tests -v
python -m ranktrace evaluate
node --check app.js
```

If sample rankings intentionally change, regenerate with `python -m ranktrace export -o demo.json`, inspect the diff, update the README metrics and rerun the tests. Check the viewer at #q02, #q12 and #q14 before release. Use only redistributable example data.
