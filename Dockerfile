FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py ./
COPY kigali_heat ./kigali_heat
COPY results ./results
COPY models ./models
COPY data ./data
COPY .streamlit/config.toml ./.streamlit/config.toml
USER 10001
ENV HOME=/tmp
EXPOSE 8501
HEALTHCHECK CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8501/_stcore/health',timeout=5)"
CMD ["python","-m","streamlit","run","app.py","--server.port=8501","--server.address=0.0.0.0"]
