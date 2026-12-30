# PostgreSQL with transparent data encryption: tables, indexes and the write-ahead log are encrypted on disk.
FROM percona/percona-distribution-postgresql:17.12
USER root
RUN install -d -o postgres -g postgres -m 700 /keys
COPY encryption.sql /docker-entrypoint-initdb.d/
USER postgres
# "Fast" shutdown: the default waits for every client and ends in a kill.
STOPSIGNAL SIGINT
CMD ["postgres", "-c", "shared_preload_libraries=pg_tde", "-c", "logging_collector=off"]
