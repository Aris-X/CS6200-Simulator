---
id: waf-web-protection
device: WAF
manual: —
rules: []
handlers: []
tests: []
sets: ["set01#T42", "set02#T47", "set03#T43", "set04#T46", "set05#T43", "set06#T47", "set07#T42", "set08#T46", "set09#T43", "set10#T42"]
status: out-of-scope
---

# pattern: waf-web-protection

## 典型题面（原文）

### set01#T42

> 在WAF上针对HTTP服务器进行URL最大个数为10，Cookies最大个数为30，Host最大长度为1024，Accept最大长度64等参数校验设置，设置严重级别为中级，超出校验数值阻断并发送邮件告警。

### set02#T47

> WAF上配置开启爬虫防护功能，防护规则名称为http爬虫，url为www.2023skills.com，自动阻止该行为；封禁时间为3600秒。

## 可变参数（各套差异）

| 套#题 | 原文摘录（完整原文见对应 tasks.md） |
|---|---|
| set01#T42 | 在WAF上针对HTTP服务器进行URL最大个数为10，Cookies最大个数为30，Host最大长度为1024，Accept最大长度64等参数校验设置，设置严重级别为中级，超出校验数值阻断并发送邮件告警。 |
| set02#T47 | WAF上配置开启爬虫防护功能，防护规则名称为http爬虫，url为www.2023skills.com，自动阻止该行为；封禁时间为3600秒。 |
| set03#T43 | 在WAF上针对HTTP服务器进行URL最大个数为10，Cookies最大个数为30，Host最大长度为1024，Accept最大长度64等参数校验设置，设置严重级别为中级，超出校验数值阻断并发送邮件告警。 |
| set04#T46 | WAF上配置开启爬虫防护功能，防护规则名称为http爬虫，url为www.2023skills.com，自动阻止该行为；封禁时间为3600秒。 |
| set05#T43 | 在WAF上针对HTTP服务器进行URL最大个数为10，Cookies最大个数为30，Host最大长度为1024，Accept最大长度64等参数校验设置，设置严重级别为中级，超出校验数值阻断并发送邮件告警。 |
| set06#T47 | WAF上配置开启爬虫防护功能，防护规则名称为http爬虫，url为www.2023skills.com，自动阻止该行为；封禁时间为3600秒。 |
| set07#T42 | 在WAF上针对HTTP服务器进行URL最大个数为10，Cookies最大个数为30，Host最大长度为1024，Accept最大长度64等参数校验设置，设置严重级别为中级，超出校验数值阻断并发送邮件告警。 |
| set08#T46 | WAF上配置开启爬虫防护功能，防护规则名称为http爬虫，url为www.2023skills.com，自动阻止该行为；封禁时间为3600秒。 |
| set09#T43 | 在WAF上针对HTTP服务器进行URL最大个数为10，Cookies最大个数为30，Host最大长度为1024，Accept最大长度64等参数校验设置，设置严重级别为中级，超出校验数值阻断并发送邮件告警; |
| set10#T42 | WAF上配置开启爬虫防护功能，当爬虫标识为Spider360，自动阻止该行为；WAF上配置阻止用户上传ZIP、DOC、JPG、RAR格式文件;WAF上配置编辑防护策略，要求客户机访问内部网站时，禁止访问*.bat的文件; |

## 实现要点与手册依据

- 手册：`manual —`。
- 规则文件：无；处理器：无；测试：无。
- WAF 的 URL/Cookie/Host 校验、Referer 防护、漏洞扫描属 WAF 设备功能，超出 CS6200 范围。
- 只作为题面索引。

## 验收点（show 回显、状态字段）

- 不适用（out-of-scope）。

## 覆盖与缺口

- 状态：**out-of-scope**；涉及 10 套。
- 溯源：`set01#T42`、`set02#T47`、`set03#T43`、`set04#T46`、`set05#T43`、`set06#T47`、`set07#T42`、`set08#T46`、`set09#T43`、`set10#T42`。
