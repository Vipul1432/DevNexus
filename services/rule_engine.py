def get_architecture_recommendation(project_type, users, tech_preference, scaling_needs):
    """
    Returns a dictionary containing architecture components based on inputs.
    """
    recommendation = {
        "frontend": "Next.js (React)",
        "backend": "",
        "database": "",
        "cache": "None",
        "message_queue": "None",
        "deployment": "",
        "reasoning": []
    }

    # 1. Tech Stack Selection
    if tech_preference == "Python":
        recommendation["backend"] = "FastAPI (High Performance) or Django (Rapid Dev)"
    elif tech_preference == "Node.js":
        recommendation["backend"] = "NestJS (Structured) or Express.js (Minimal)"
    elif tech_preference == ".NET":
        recommendation["backend"] = "ASP.NET Core"
    elif tech_preference == "Java":
        recommendation["backend"] = "Spring Boot"
    else:
        recommendation["backend"] = "Go (High Concurrency) or Python FastAPI"

    # 2. Database & Scaling Logic
    if project_type == "Data pipeline":
         recommendation["database"] = "PostgreSQL + TimescaleDB (Time-series) or Snowflake"
         recommendation["backend"] = "Python (Airflow/Prefect)"
    elif users == "Enterprise scale" or scaling_needs == "High":
        recommendation["database"] = "PostgreSQL (Primary) + Read Replicas"
        recommendation["cache"] = "Redis Cluster"
        recommendation["message_queue"] = "Apache Kafka or RabbitMQ"
        recommendation["deployment"] = "Kubernetes (EKS/GKE/AKS)"
        recommendation["reasoning"].append("High scale requires distributed caching and event-driven architecture.")
    elif users == "10k–1M":
        recommendation["database"] = "PostgreSQL (Managed RDS)"
        recommendation["cache"] = "Redis"
        recommendation["message_queue"] = "RabbitMQ"
        recommendation["deployment"] = "AWS ECS or Docker Swarm"
    else:
        recommendation["database"] = "PostgreSQL or SQLite (Dev)"
        recommendation["deployment"] = "Docker Compose / PaaS (Vercel/Render)"

    # 3. Microservices vs Monolith
    if project_type == "Microservices" or (users == "Enterprise scale" and scaling_needs == "High"):
        recommendation["architecture_style"] = "Microservices"
        recommendation["deployment"] = "Kubernetes with Istio Service Mesh"
    else:
        recommendation["architecture_style"] = "Modular Monolith"
    
    return recommendation
