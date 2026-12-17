variable "aws_region" {
  description = "Регіон AWS"
  type        = string
  default     = "eu-central-1"
}

variable "project" {
  description = "Префікс імен усіх ресурсів"
  type        = string
  default     = "blog-api"
}

variable "db_instance_class" {
  description = "Клас інстансу RDS (Free Tier: db.t3.micro або db.t4g.micro)"
  type        = string
  default     = "db.t4g.micro"
}

variable "app_cpu" {
  description = "CPU для задачі Fargate (256 = 0.25 vCPU)"
  type        = number
  default     = 256
}

variable "app_memory" {
  description = "Пам'ять для задачі Fargate, MiB"
  type        = number
  default     = 512
}

variable "min_tasks" {
  description = "Мінімальна кількість екземплярів застосунку (автомасштабування)"
  type        = number
  default     = 1
}

variable "max_tasks" {
  description = "Максимальна кількість екземплярів застосунку (за умовою лаби — не більше 4)"
  type        = number
  default     = 3
}

variable "cpu_target" {
  description = "Цільове середнє завантаження CPU для автомасштабування, %"
  type        = number
  default     = 60
}

variable "cpu_alarm_threshold" {
  description = "Поріг CPU для сповіщення, %"
  type        = number
  default     = 70
}

variable "alert_email" {
  description = "Пошта, на яку приходять сповіщення CloudWatch"
  type        = string
}

variable "cache_enabled" {
  description = "Чи використовувати Redis-кеш для GET /posts (false — для прогону без кешу)"
  type        = bool
  default     = true
}

variable "image_tag" {
  description = "Тег образу для першої ревізії task definition. Перед apply образ з цим тегом має бути в ECR (див. README)."
  type        = string
  default     = "v1"
}

variable "use_nat_gateway" {
  description = <<-EOT
    true  — задачі ECS у приватних підмережах без публічних IP, вихід в інтернет через NAT Gateway (~33 $/міс).
    false — задачі в публічних підмережах з публічним IP лише для вихідного трафіку (pull з ECR, логи);
            вхідний трафік усе одно дозволено тільки від балансувальника (security group).
  EOT
  type        = bool
  default     = false
}
