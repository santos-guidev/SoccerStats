FROM python:3.10-slim
WORKDIR /opt/footy
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY . /opt/footy
ENV PYTHONUNBUFFERED=1
EXPOSE 8501
CMD ["streamlit", "run", "app/streamlit_app.py", "--server.port=8501", "--server.address=0.0.0.0"]
