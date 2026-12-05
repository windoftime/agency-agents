---
id: STD-0020
title: 生成树边缘端口与 BPDU 保护规范
category: standards
status: active
module: L2/STP
versions: all
owner: 李工
updated: 2026-05-20
tags: stp, rstp, mstp, 边缘端口, bpdu-guard
---
# 生成树边缘端口与 BPDU 保护规范

## 边缘端口

接入层面向终端的端口必须配置为边缘端口，直接进入转发状态，不参与生成树计算。

## BPDU 保护

开启 BPDU 保护后，边缘端口收到 BPDU 报文时立即进入 err-disable 状态并上报告警。
err-disable 端口默认不自动恢复；配置自动恢复时，恢复间隔不得小于 30 秒。

## 拓扑变化处理

非边缘端口状态变化触发 TC 报文。收到 TC 后，MAC 地址表按端口快速老化，不允许全表清空。
