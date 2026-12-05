---
id: REQ-0108
title: MLAG peer-link 故障处理
category: requirements
status: approved
module: L2/MLAG
versions: V200R005
owner: 赵工
updated: 2026-10-08
tags: mlag, peer-link, 双主, 跨设备聚合
---
# MLAG peer-link 故障处理

## 背景

汇聚层两台设备组成 MLAG。peer-link 断开而心跳链路正常时，需要避免两台设备同时转发造成环路或流量黑洞。

## 功能描述

peer-link 断开且心跳正常时，备设备将除 peer-link 与保留端口外的所有 MLAG 成员端口置为 Error-Down。
peer-link 恢复后，备设备延迟 240 秒再恢复成员端口，等待表项同步完成。

## 验收标准

peer-link 断开后 1 秒内完成备设备端口关闭；恢复过程中业务中断不超过 1 秒。
