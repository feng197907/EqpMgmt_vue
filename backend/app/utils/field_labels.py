"""中文展示标签：数据库保存稳定的英文枚举，界面与导出统一转中文。

These mappings are display-only. Filters, storage and API payloads keep the
original ASCII values so existing data and integrations remain unchanged.
"""

from typing import Any, Mapping

SPARE_CATEGORY_LABELS = {
    "mechanical": "机械件",
    "electrical": "电气件",
    "seal": "密封件",
    "filter": "过滤耗材",
    "lubricant": "润滑油品",
    "other": "其他",
}

DEVICE_STATUS_LABELS = {
    "active": "运行中",
    "maintenance": "维护中",
    "inactive": "停用",
    "retired": "报废",
    "debug": "调试",
    "standby": "待机",
    "repair": "维修",
}

DOC_TYPE_LABELS = {
    "device_history": "设备履历表",
    "history": "设备履历表",
    "urs": "URS",
    "dq": "DQ报告",
    "iq": "IQ报告",
    "oq": "OQ报告",
    "pq": "PQ报告",
    "calibration": "校准记录",
    "maintenance": "维护记录",
    "repair": "维修记录",
    "deviation": "偏差报告",
    "change": "变更记录",
    "drawing": "图纸",
    "manual": "手册",
    "book": "手册",
    "certificate": "证书",
    "sop": "SOP规程",
    "other": "其他",
}

DOCUMENT_STATUS_LABELS = {
    "draft": "草稿",
    "pending": "待审批",
    "active": "已生效",
    "archived": "已归档",
    "approved": "已通过",
    "rejected": "已拒绝",
}

BORROW_STATUS_LABELS = {
    "borrowed": "借出",
    "returned": "已归还",
    "overdue": "已逾期",
}

APPROVAL_STATUS_LABELS = {
    "pending": "待审批",
    "approved": "已通过",
    "rejected": "已拒绝",
}

WORK_ORDER_STATUS_LABELS = {
    "pending": "待开始",
    "in_progress": "进行中",
    "pending_accept": "待验收",
    "completed": "已完成",
    "cancelled": "已取消",
}

WORK_ORDER_PRIORITY_LABELS = {
    "low": "低",
    "normal": "普通",
    "high": "高",
}

MAINTENANCE_TYPE_LABELS = {
    "calibration": "校准",
    "preventive": "预防性维护",
    "corrective": "故障维修",
    "inspection": "定期检查",
    "predictive": "预测性维护",
    "emergency": "应急维修",
}

MAINTENANCE_RESULT_LABELS = {
    "qualified": "合格",
    "unqualified": "不合格",
    "pass": "合格",
    "fail": "不合格",
    "pending": "待处理",
    "fixed": "已修复",
    "na": "不适用",
}

URGENCY_LABELS = {
    "success": "正常",
    "warning": "即将到期",
    "danger": "已过期",
    "info": "临近到期",
    "high": "高",
    "medium": "中",
    "low": "低",
}

CHECK_RESULT_LABELS = {
    "pass": "合格",
    "fail": "不合格",
    "na": "不适用",
}

CALIBRATION_RESULT_LABELS = MAINTENANCE_RESULT_LABELS

JUDGMENT_TYPE_LABELS = {
    "pass_fail": "合格/不合格",
    "yes_no": "是/否",
}

CALIBRATION_TYPE_LABELS = {
    "internal": "内校",
    "external": "外校",
}

ESIGN_MEANING_LABELS = {
    "approved": "审批通过",
    "reviewed": "已审核",
    "executed": "已执行",
    "released": "已放行",
    "signed": "已签署",
}

ESIGN_RECORD_TYPE_LABELS = {
    "approval": "审批",
    "maintenance_plan": "维护计划",
    "maintenance_record": "维护记录",
    "document": "文档",
    "device_change": "设备变更",
    "work_order": "工单",
    "calibration": "校准记录",
}

USER_ROLE_LABELS = {
    "admin": "管理员",
    "qa_manager": "质量经理",
    "equipment_engineer": "设备工程师",
    "validation_engineer": "验证工程师",
    "archivist": "档案管理员",
    "production_supervisor": "生产主管",
    "metrology_engineer": "计量工程师",
}

SPARE_ALERT_TYPE_LABELS = {
    "low_stock": "库存不足",
    "out_of_stock": "缺货",
    "over_stock": "超量",
    "normal": "正常",
}

AUDIT_ACTION_LABELS = {
    "approve_device_change": "通过设备变更",
    "approve_request": "通过审批",
    "archive_doc_version": "归档文档版本",
    "borrow_document": "借阅文档",
    "cancel_password_reset": "撤销密码重置",
    "change_password": "修改密码",
    "close_maintenance_plan": "关闭维护计划",
    "consume_spare_part": "消耗备件",
    "create_admin_cli": "命令行创建管理员",
    "create_calibration_record": "新增校准记录",
    "create_checklist_template": "新增检查项模板",
    "create_device": "新增设备",
    "create_device_change": "提交设备变更",
    "create_maintenance_plan": "新增维护计划",
    "create_maintenance_record": "新增维护记录",
    "create_password_reset": "申请密码重置",
    "create_repair_record": "新增维修记录",
    "advance_plan_by_repair": "维修完成更新计划",
    "create_signature": "创建签名",
    "create_spare_part": "新增备件",
    "create_user": "新增用户",
    "create_work_order": "新增工单",
    "delete_borrow_record": "删除借阅记录",
    "delete_device": "删除设备",
    "delete_document": "删除文档",
    "delete_maintenance_plan": "删除维护计划",
    "delete_repair_record": "删除维修记录",
    "delete_signature": "删除签名",
    "delete_spare_part": "删除备件",
    "delete_user": "删除用户",
    "download_doc_version": "下载历史版本",
    "download_document": "下载文档",
    "download_documents_zip": "批量下载文档",
    "execute_work_order": "执行工单",
    "export_audit_log": "导出审计日志",
    "export_calibration_profiles": "导出校准档案",
    "export_devices": "导出设备台账",
    "export_documents": "导出文档清单",
    "import_devices": "导入设备台账",
    "inbound_spare_part": "备件入库",
    "complete_calibration": "完成校准",
    "preview_document": "在线预览文档",
    "process_password_reset": "处理密码重置",
    "reject_device_change": "驳回设备变更",
    "reject_request": "驳回审批",
    "reset_password_cli": "命令行重置密码",
    "resolve_alert": "处理库存预警",
    "return_document": "归还文档",
    "review_document": "文档复审",
    "send_notification": "发送消息通知",
    "start_work_order": "开始工单",
    "submit_document": "提交文档",
    "submit_work_order": "提交工单执行结果",
    "unlock_esign": "解锁签名",
    "update_calibration_profile": "更新校准档案",
    "update_device": "更新设备",
    "update_maintenance_plan": "更新维护计划",
    "update_role_permissions": "更新角色权限",
    "update_setting": "更新系统设置",
    "update_spare_part": "更新备件",
    "update_user": "更新用户",
    "upload_document": "上传文档",
    "upsert_calibration_profile": "维护校准档案",
    "accept_work_order": "验收工单",
    "cancel_work_order": "取消工单",
}

AUDIT_TARGET_LABELS = {
    "approval": "审批单",
    "audit_log": "审计日志",
    "borrow_record": "借阅记录",
    "calibration_profile": "校准档案",
    "calibration_record": "校准记录",
    "checklist_template": "检查项模板",
    "device": "设备",
    "device_change": "设备变更",
    "document": "文档",
    "electronic_signature": "电子签名",
    "esign_lockout": "签名锁定",
    "maintenance_plan": "维护计划",
    "maintenance_record": "维护记录",
    "password_reset": "密码重置",
    "repair_record": "维修记录",
    "spare_part": "备件",
    "spare_part_alert": "库存预警",
    "system_setting": "系统设置",
    "user": "用户",
    "work_order": "工单",
}

_AUDIT_VERBS = {
    "accept": "验收",
    "approve": "通过",
    "archive": "归档",
    "borrow": "借阅",
    "cancel": "取消",
    "change": "修改",
    "close": "关闭",
    "consume": "消耗",
    "create": "新增",
    "delete": "删除",
    "download": "下载",
    "execute": "执行",
    "export": "导出",
    "import": "导入",
    "inbound": "入库",
    "preview": "预览",
    "process": "处理",
    "reject": "驳回",
    "reset": "重置",
    "resolve": "处理",
    "return": "归还",
    "review": "复审",
    "send": "发送",
    "start": "开始",
    "submit": "提交",
    "unlock": "解锁",
    "update": "更新",
    "upload": "上传",
    "upsert": "维护",
}

_AUDIT_NOUNS = {
    "admin": "管理员",
    "alert": "预警",
    "audit": "审计日志",
    "calibration": "校准",
    "checklist": "检查项模板",
    "device": "设备",
    "document": "文档",
    "esign": "签名",
    "log": "日志",
    "maintenance": "维护",
    "notification": "通知",
    "password": "密码",
    "permission": "权限",
    "profile": "档案",
    "record": "记录",
    "repair": "维修记录",
    "reset": "重置申请",
    "role": "角色",
    "setting": "设置",
    "signature": "签名",
    "spare": "备件",
    "user": "用户",
    "version": "版本",
    "work": "工单",
}


def label(value: Any, *maps: Mapping[str, str]) -> Any:
    """Return the first matching Chinese label, otherwise the original value."""
    if value is None or value == "":
        return ""
    for mapping in maps:
        if value in mapping:
            return mapping[value]
    return value


def audit_action_label(value: str) -> str:
    """Translate known audit actions, with a verb/noun fallback for new ones."""
    if not value:
        return ""
    if value in AUDIT_ACTION_LABELS:
        return AUDIT_ACTION_LABELS[value]
    tokens = str(value).split("_")
    if tokens and tokens[0] in _AUDIT_VERBS:
        verb = _AUDIT_VERBS[tokens[0]]
        noun = "".join(_AUDIT_NOUNS.get(t, "") for t in tokens[1:])
        if noun:
            return f"{verb}{noun}"
    return value


def audit_target_label(value: str) -> str:
    """Translate audit target types."""
    return label(value, AUDIT_TARGET_LABELS)
