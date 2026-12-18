FROM public.ecr.aws/lambda/python:3.12
COPY api/requirements.txt ${LAMBDA_TASK_ROOT}/
RUN pip install --no-cache-dir -r requirements.txt
COPY analyzer/rules.py analyzer/explain.py analyzer/official_signers.py analyzer/links.py analyzer/scam_text.py ${LAMBDA_TASK_ROOT}/
COPY api/handler.py api/pdf_pack.py api/sqs_worker.py ${LAMBDA_TASK_ROOT}/
COPY api/fonts ${LAMBDA_TASK_ROOT}/fonts
CMD ["handler.handler"]
