FROM public.ecr.aws/lambda/python:3.11

ENV PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_ONLY_BINARY=:all:

COPY requirements.txt .
RUN python -m pip install --upgrade pip \
    && pip install -r requirements.txt --target "${LAMBDA_TASK_ROOT}"

COPY app ${LAMBDA_TASK_ROOT}/app
COPY assets ${LAMBDA_TASK_ROOT}/assets

CMD ["app.lambda_handler.handler"]
