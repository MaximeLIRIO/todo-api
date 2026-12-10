# 1. Image de base : Python officiel, version légère
FROM python:3.13-slim

# 2. Dossier de travail dans le conteneur
WORKDIR /app

# 3. On installe les dépendances d'abord (meilleur cache)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 4. Puis on copie le code
COPY app.py .

# 5. On ne tourne pas en root
RUN useradd --create-home appuser
USER appuser

# 6. Version de l'app, modifiable au build avec --build-arg
ARG APP_VERSION=v1
ENV APP_VERSION=$APP_VERSION

# 7. Port écouté et commande de démarrage
EXPOSE 5000
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "2", "app:app"]