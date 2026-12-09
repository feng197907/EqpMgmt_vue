# syntax=docker/dockerfile:1
# DMS 前端镜像 — Nginx 托管 Vue 构建产物 + 反向代理 /api
FROM nginx:1.27-alpine

ENV TZ=Asia/Shanghai

# 时区
RUN apk add --no-cache tzdata \
 && cp /usr/share/zoneinfo/$TZ /etc/localtime \
 && echo $TZ > /etc/timezone

# 站点配置
COPY deploy/nginx-dms.conf /etc/nginx/conf.d/default.conf

# 前端构建产物（由本地 npm run build 生成后上传）
COPY frontend/dist /usr/share/nginx/html

EXPOSE 80

HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
    CMD wget -q --spider http://127.0.0.1/ || exit 1
