from fastapi import Request

from backend.app.services.service_registry import ServiceRegistry


def get_services(request: Request) -> ServiceRegistry:
    return request.app.state.services

