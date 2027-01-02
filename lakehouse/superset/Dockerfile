FROM apache/superset:6.1.0
USER root
COPY butuh.txt /app/butuh.txt
RUN . /app/.venv/bin/activate && uv pip install --no-cache -r /app/butuh.txt
COPY superset_config.py /app/pythonpath/superset_config.py
COPY siapkan.py papan.py ramalan.py video.py pintu_mcp.py /app/rumah/
USER superset
