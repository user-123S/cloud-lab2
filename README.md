# Blog API — Лабораторні роботи 1–2 (Cloud Services)

REST API блогу (автори й пости) на **Python + FastAPI** з базою **MySQL**. Застосунок запакований у Docker і розгорнутий в **AWS**: ECS Fargate за Application Load Balancer, база — RDS MySQL у приватній підмережі. Уся інфраструктура описана в **Terraform**.

Лаба 1: **1** (контейнер), **2** (Terraform + хмара), **3** (мережева ізоляція), **4** (load balancer).
Лаба 2: **1** (автомасштабування), **2** (навантажувальний тест), **3** (панель моніторингу), **4** (сповіщення), **5** (кеш у Redis).

**Публічна адреса:** `http://<вивід app_url>` · Swagger: `http://<вивід app_url>/docs`

## Архітектура

```
Інтернет ──HTTP:80──► ALB (public subnets, 2 AZ)
                        │ :8000, health check GET /health
                        ▼
                  ECS Fargate, 1–3 задачі (SG: тільки від ALB)  ── автомасштабування за CPU 60 %
                        │ :3306                 │ :6379
                        ▼                       ▼
                  RDS MySQL               Redis (окремий ECS-сервіс,
                  (private subnets)        redis.blog-api.internal)

CloudWatch: панель із 5 графіків + тривога CPU > 70 % → SNS → лист на пошту

Пароль БД: random_password → SSM Parameter Store (SecureString) → змінна середовища DB_PASSWORD
```

## Структура

```
app/            main.py (FastAPI, /health), cache.py (Redis), config.py, db.py, models.py, schemas.py, routers/
Dockerfile
compose.yaml    застосунок + MySQL + Redis локально
terraform/      network.tf, security.tf, ecr.tf, rds.tf, secrets.tf, iam.tf, ecs.tf, alb.tf, outputs.tf
                autoscaling.tf, dashboard.tf, alerts.tf, redis.tf     ← лаба 2
loadtest/       script.js — сценарій k6
docs/           AUTOSCALING.md, LOADTEST.md, ALERTS.md, CACHE.md
```

## Ендпоінти

| Метод | Шлях | Опис |
|---|---|---|
| GET | `/health` | health check (перевіряє і базу) |
| GET | `/stats/db` | кількість SELECT у MySQL (для порівняння з кешем) |
| GET / POST | `/authors` | список / створити автора |
| GET / PUT / DELETE | `/authors/{id}` | автор |
| GET | `/authors/{id}/posts` | пости автора |
| GET / POST | `/posts` | список (кешується в Redis на 30 с) / створити пост |
| GET / PATCH / DELETE | `/posts/{id}` | пост |

## Локально (завдання 1)

Запуск — `docker compose up --build`, після цього Swagger доступний на http://localhost:8000/docs.
Зупинка — `docker compose down`, дані бази лишаються у volume `mysql-data`.

```bash
docker compose up --build
docker compose down
```

## Розгортання в AWS (завдання 2–4)

Потрібні AWS CLI (`aws configure` від IAM-користувача, не root), Terraform ≥ 1.6 і Docker.

У `terraform.tfvars` треба вписати свою пошту в `alert_email`, на неї приходитимуть сповіщення.

Спершу створити лише реєстр образів, щоб було куди пушити образ:

```bash
cd terraform
cp terraform.tfvars.example terraform.tfvars
terraform init
terraform apply -target=aws_ecr_repository.app
```

Зібрати і запушити образ `v1`:

```bash
REPO=$(terraform output -raw ecr_repository_url)
aws ecr get-login-password --region eu-central-1 | docker login --username AWS --password-stdin ${REPO%/*}
docker build --platform linux/amd64 -t $REPO:v1 ..
docker push $REPO:v1
```

Створити всю решту інфраструктури (~10 хв, найдовше створюється RDS):

```bash
terraform apply
terraform output app_url
```

**Нова версія:** зібрати й запушити `:v2`, потім `terraform apply -var image_tag=v2`.
**Видалити все:** `terraform destroy`.

### Мережа
При `use_nat_gateway = false` (за замовчуванням) задачі Fargate стоять у публічних підмережах із публічною IP, але лише для вихідного трафіку (pull з ECR, логи, SSM). Вхідне з'єднання security group дозволяє тільки від ALB. При `true` задачі переїжджають у приватні підмережі за NAT Gateway (≈ 33 $/міс).

ALB (~16 $/міс) і Fargate не входять у Free Tier, тому **після перевірки треба виконати `terraform destroy`**.

## Лаба 2: масштабування, моніторинг, кеш

Після `terraform apply`:

1. Підтвердити підписку в листі "AWS Notification - Subscription Confirmation", інакше сповіщення не прийдуть.
2. Відкрити панель: `terraform output dashboard_url`.
3. Запустити навантаження (10 хв) з кореня репозиторію:

```powershell
docker run --rm -v ${PWD}/loadtest:/scripts -e BASE_URL=$(terraform -chdir=terraform output -raw app_url) grafana/k6 run /scripts/script.js
```

Кеш вимикається через `terraform apply -var cache_enabled=false`. Після кожного тесту перевірити, що кількість задач повернулася до 1.
Деталі — у [docs/AUTOSCALING.md](docs/AUTOSCALING.md), [docs/LOADTEST.md](docs/LOADTEST.md), [docs/ALERTS.md](docs/ALERTS.md), [docs/CACHE.md](docs/CACHE.md).

Container Insights і Redis-задача коштують трохи понад Free Tier, тож після захисту — `terraform destroy`.
