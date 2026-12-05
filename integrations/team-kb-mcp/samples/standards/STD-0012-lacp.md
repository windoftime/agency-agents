---
id: STD-0012
title: LACP 链路聚合实现规范
category: standards
status: active
module: L2/LACP
versions: V200R003 及以后
owner: 张工
updated: 2026-09-14
supersedes: STD-0005
tags: lacp, 链路聚合, 802.1AX, eth-trunk
---
# LACP 链路聚合实现规范

## 超时设置

默认使用慢速超时（Long Timeout，90 秒）。对端为服务器网卡且业务要求快速切换时，允许配置快速超时（Short Timeout，3 秒）。
配置快速超时的聚合组，LACPDU 必须进入高优先级 CPU 队列，参见 BUG-3301。

## 成员端口约束

同一聚合组的成员端口速率、双工模式必须一致，不一致的端口保持 Unselected 状态，不得参与转发。
单个聚合组最多 16 个成员端口，其中最多 8 个处于 Selected 状态。

## 负载分担

默认负载分担算法基于源目 IP 地址与 L4 端口的哈希。
修改哈希算法时，必须同步刷新硬件聚合表项，不允许出现新旧算法混用的中间状态。
