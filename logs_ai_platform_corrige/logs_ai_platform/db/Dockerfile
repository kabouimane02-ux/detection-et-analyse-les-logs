# ---------------------------------------------------------------------------
# Image "db" : MySQL 8, avec un jeu de caractères correct pour les logs
# (accents, emojis éventuels dans les messages de logs, etc.)
# ---------------------------------------------------------------------------
FROM mysql:8.0

# Force utf8mb4 (par défaut MySQL 8 utilise déjà utf8mb4, mais on le rend
# explicite pour éviter toute régression si l'image de base change).
COPY charset.cnf /etc/mysql/conf.d/charset.cnf
