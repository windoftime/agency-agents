---
id: STD-0031
title: 转发面 C 代码编码规范
category: standards
status: active
module: Platform/Fastpath
versions: all
owner: 王工
updated: 2026-07-01
tags: c, 编码规范, 转发面, 内存, 锁
---
# 转发面 C 代码编码规范

## 内存分配

报文处理路径中禁止调用 malloc、free 及任何可能睡眠的内存分配接口。
报文缓冲区必须从预分配的内存池获取，内存池耗尽时丢包并计数，不得阻塞等待。

## 锁的使用

报文处理路径禁止使用可睡眠的互斥锁。多核共享的统计计数使用每核计数器，读取时汇总。
控制面更新转发表时使用 RCU，旧表项在宽限期结束后释放。

## 日志

报文处理路径中的日志必须限速，默认每秒不超过 10 条。
