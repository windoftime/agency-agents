---
id: BUG-3417
title: BUG-3417 收到 TC 后 MAC 表全表清空导致广播风暴
category: bugs
status: fixed
module: L2/STP
versions: V200R003C10
fixed_in: V200R003C30
commit: b21e4d0
updated: 2026-08-02
tags: stp, tc, mac 老化, 广播
---
# BUG-3417 收到 TC 后 MAC 表全表清空导致广播风暴

## 现象

接入交换机下挂终端频繁上下线时，上游汇聚设备 MAC 表反复清空，未知单播泛洪导致带宽打满。

## 根因

TC 处理函数调用了全局 MAC 清空接口，而不是按端口老化。

## 修复方案

改为仅老化收到 TC 的实例中非边缘端口学习到的表项，符合 STD-0020。
