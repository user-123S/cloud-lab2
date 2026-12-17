locals {
  ecs_dims = ["ClusterName", aws_ecs_cluster.main.name, "ServiceName", aws_ecs_service.app.name]
  alb_dims = ["LoadBalancer", aws_lb.app.arn_suffix]

  widget = { region = var.aws_region, period = 60, view = "timeSeries" }
}

resource "aws_cloudwatch_dashboard" "main" {
  dashboard_name = var.project

  dashboard_body = jsonencode({
    widgets = [
      {
        type = "metric", x = 0, y = 0, width = 12, height = 6
        properties = merge(local.widget, {
          title = "Кількість екземплярів"
          stat  = "Average"
          metrics = [
            concat(["ECS/ContainerInsights", "DesiredTaskCount"], local.ecs_dims, [{ label = "бажана" }]),
            concat(["ECS/ContainerInsights", "RunningTaskCount"], local.ecs_dims, [{ label = "фактична" }]),
          ]
          yAxis = { left = { min = 0, max = var.max_tasks + 1 } }
        })
      },
      {
        type = "metric", x = 12, y = 0, width = 12, height = 6
        properties = merge(local.widget, {
          title   = "CPU сервісу, %"
          stat    = "Average"
          metrics = [concat(["AWS/ECS", "CPUUtilization"], local.ecs_dims, [{ label = "середній CPU" }])]
          yAxis   = { left = { min = 0, max = 100 } }
          annotations = {
            horizontal = [
              { label = "ціль масштабування", value = var.cpu_target },
              { label = "поріг сповіщення", value = var.cpu_alarm_threshold, color = "#d62728" },
            ]
          }
        })
      },
      {
        type = "metric", x = 0, y = 6, width = 8, height = 6
        properties = merge(local.widget, {
          title   = "Запити за хвилину"
          stat    = "Sum"
          metrics = [concat(["AWS/ApplicationELB", "RequestCount"], local.alb_dims, [{ label = "запити" }])]
        })
      },
      {
        type = "metric", x = 8, y = 6, width = 8, height = 6
        properties = merge(local.widget, {
          title   = "Латентність p95, с"
          stat    = "p95"
          metrics = [concat(["AWS/ApplicationELB", "TargetResponseTime"], local.alb_dims, [{ label = "p95" }])]
          yAxis   = { left = { min = 0 } }
        })
      },
      {
        type = "metric", x = 16, y = 6, width = 8, height = 6
        properties = merge(local.widget, {
          title   = "Відповіді 5xx за хвилину"
          stat    = "Sum"
          metrics = [concat(["AWS/ApplicationELB", "HTTPCode_Target_5XX_Count"], local.alb_dims, [{ label = "5xx" }])]
          yAxis   = { left = { min = 0 } }
        })
      },
    ]
  })
}
