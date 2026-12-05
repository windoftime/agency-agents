---
id: REQ-0115
title: IGMP Snooping 快速离开
category: requirements
status: implemented
module: L2/IGMP
versions: V200R003C20
owner: 孙工
updated: 2026-04-11
tags: igmp, snooping, 组播, fast-leave
---
# IGMP Snooping 快速离开

## 功能描述

在 VLAN 下开启快速离开后，端口收到 IGMPv2 Leave 报文时立即删除该端口的组播转发表项，不再发送特定组查询。

## 约束与规格

快速离开只允许在每个端口仅连接一个组播接收者的场景下开启，配置时必须给出提示。
