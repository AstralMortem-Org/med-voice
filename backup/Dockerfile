# Not older than any server it copies: 17 in Compose, 18 in AutoDeploy.
FROM postgres:18-alpine
RUN apk add --no-cache restic
# The backend's user owns the shared folder, whichever container starts first.
RUN install -d -o 1000 -g 1000 /data /data/media
COPY backup.sh /usr/local/bin/backup
HEALTHCHECK --start-period=10m --interval=5m CMD find /tmp/last-backup -mmin -1560 | grep -q .
ENTRYPOINT ["backup"]
CMD ["schedule"]
