# Operator should supply a verified base image digest for deployment.
ARG BASE_IMAGE=python:3.13-slim
FROM ${BASE_IMAGE}
WORKDIR /tmp
COPY src/ix_blackfox /opt/blackfox/src/ix_blackfox
COPY src/ix_zero /opt/blackfox/src/ix_zero
ENV PYTHONDONTWRITEBYTECODE=1
USER 65534:65534
ENTRYPOINT ["python", "-I", "-B", "-c", "import sys;sys.path.insert(0,'/opt/blackfox/src');from ix_blackfox.engineering.worker import main;main()"]
