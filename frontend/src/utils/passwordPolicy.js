/**
 * 前端密码策略校验 —— 与后端 backend/app/core/security.py
 * 的 _validate_password_policy 保持一致，避免前端提示与实际规则不符。
 */

export const PASSWORD_MIN_LENGTH = 8

export const PASSWORD_HINT = '至少 8 位，需包含大写字母、小写字母和数字'

/** 返回中文错误提示，空字符串表示通过 */
export function validatePassword(password, { allowEmpty = false } = {}) {
  if (!password) return allowEmpty ? '' : '请输入密码'
  if (String(password).length < PASSWORD_MIN_LENGTH) {
    return `密码长度不能少于 ${PASSWORD_MIN_LENGTH} 位`
  }
  if (!/[A-Z]/.test(password)) return '密码必须包含至少一个大写字母'
  if (!/[a-z]/.test(password)) return '密码必须包含至少一个小写字母'
  if (!/\d/.test(password)) return '密码必须包含至少一个数字'
  return ''
}
