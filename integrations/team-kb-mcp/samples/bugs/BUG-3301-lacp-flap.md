---
id: BUG-3301
title: BUG-3301 CPU 高负载时聚合组成员端口频繁震荡
category: bugs
status: fixed
module: L2/LACP
versions: V200R003C10
fixed_in: V200R003C20
commit: 7f3a9c1
updated: 2026-06-30
tags: lacp, 震荡, cpu 队列
---
# BUG-3301 CPU 高负载时聚合组成员端口频繁震荡

## 现象

CPU 占用率超过 80% 时，配置快速超时的聚合组成员端口反复 Selected/Unselected 切换。

## 根因

LACPDU 与 ARP、ICMP 等报文共用同一个 CPU 接收队列。队列拥塞时 LACPDU 处理超过 3 秒，对端判定超时。

## 修复方案

为 LACPDU 单独分配高优先级 CPU 接收队列，并在 CPCAR 中单独限速。
