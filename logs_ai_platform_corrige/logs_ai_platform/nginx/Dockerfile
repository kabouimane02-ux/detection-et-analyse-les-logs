# ---------------------------------------------------------------------------
# Image "nginx" : reverse proxy devant le service Flask/Gunicorn
# ---------------------------------------------------------------------------
FROM nginx:stable-alpine

# On "bake" la configuration dans l'image (plus besoin de bind-mount en
# production ; l'image est autonome et reproductible).
COPY default.conf /etc/nginx/conf.d/default.conf

EXPOSE 80

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=5 \
    CMD wget -qO- http://localhost/ >/dev/null 2>&1 || exit 1
