"""
FastMCP Server with Scalekit RemoteOAuth Integration

This example demonstrates how to create an MCP server using FastMCP framework
with Scalekit as the OAuth provider for authentication and authorization.
"""

import os
import json
from typing import List, Dict, Any, Optional
from fastmcp import FastMCP
from fastmcp.server.auth import RemoteAuthProvider
from fastmcp.server.auth.providers.jwt import JWTVerifier
from pydantic import AnyHttpUrl
from dotenv import load_dotenv
import jwt
from fastmcp.server.context import request_ctx

# Load environment variables from .env file
load_dotenv()


# Environment variables for Scalekit configuration
SCALEKIT_ENVIRONMENT_URL = os.getenv("SCALEKIT_ENVIRONMENT_URL", "https://your-env.scalekit.com")
SCALEKIT_CLIENT_ID = os.getenv("SCALEKIT_CLIENT_ID")
SCALEKIT_CLIENT_SECRET = os.getenv("SCALEKIT_CLIENT_SECRET")
SCALEKIT_RESOURCE_ID = os.getenv("SCALEKIT_RESOURCE_ID")
SERVER_BASE_URL = os.getenv("SERVER_BASE_URL", "https://your-server.com")

# Scalekit OAuth endpoints
SCALEKIT_JWKS_URI = f"{SCALEKIT_ENVIRONMENT_URL}/keys"
SCALEKIT_ISSUER = SCALEKIT_ENVIRONMENT_URL
SCALEKIT_AUTHORIZATION_SERVER = f"{SCALEKIT_ENVIRONMENT_URL}/resources/{SCALEKIT_RESOURCE_ID}"

# Configure JWT token verifier for Scalekit
token_verifier = JWTVerifier(
    jwks_uri=SCALEKIT_JWKS_URI,
    issuer=SCALEKIT_ISSUER,
    audience=SERVER_BASE_URL
)

# Configure RemoteOAuth provider
auth = RemoteAuthProvider(
    token_verifier=token_verifier,
    authorization_servers=[AnyHttpUrl(SCALEKIT_AUTHORIZATION_SERVER)],
    base_url=SERVER_BASE_URL
)

# Create FastMCP server with Scalekit authentication
mcp = FastMCP(
    name="Scalekit Example MCP Server",
    auth=auth
)


# Example protected tools
@mcp.tool
def get_user_profile(user_id: str) -> Dict[str, Any]:
    """
    Get user profile information.
    This tool requires authentication via Scalekit OAuth.
    """
    # In a real implementation, you would:
    # 1. Extract user info from the validated JWT token
    # 2. Fetch user data from your database/API
    # 3. Apply scope-based authorization checks

    return {
        "user_id": user_id,
        "name": "John Doe",
        "email": "john.doe@example.com",
        "organization": "Acme Corp",
        "roles": ["user", "admin"]
    }


@mcp.tool
def list_organizations() -> List[Dict[str, Any]]:
    """
    List organizations accessible to the authenticated user.
    Requires 'organizations:read' scope.
    """
    # Example implementation with scope checking
    # In practice, you'd extract and validate scopes from the JWT token

    organizations = [
        {
            "id": "org_123",
            "name": "Acme Corp",
            "domain": "acme.com",
            "members_count": 150
        },
        {
            "id": "org_456",
            "name": "Beta Inc",
            "domain": "beta.com",
            "members_count": 75
        }
    ]

    return organizations


@mcp.tool
def create_resource(name: str, description: str, organization_id: str) -> Dict[str, Any]:
    """
    Create a new resource in the specified organization.
    Requires 'resources:write' scope.
    """
    # Example resource creation with authorization
    resource = {
        "id": f"resource_{hash(name)}",
        "name": name,
        "description": description,
        "organization_id": organization_id,
        "created_at": "2024-01-15T10:30:00Z",
        "created_by": "authenticated_user_id"
    }

    return resource


@mcp.tool
def get_api_metrics() -> Dict[str, Any]:
    """
    Get API usage metrics for the authenticated user's organization.
    Requires 'metrics:read' scope.
    """
    return {
        "requests_today": 1250,
        "requests_this_month": 45000,
        "rate_limit_remaining": 4750,
        "quota_used_percent": 65.2,
        "top_endpoints": [
            {"endpoint": "/api/users", "requests": 500},
            {"endpoint": "/api/organizations", "requests": 300},
            {"endpoint": "/api/resources", "requests": 200}
        ]
    }


@mcp.tool
def get_token_claims() -> Dict[str, Any]:
    """
    Extract and return all claims from the current JWT access token.
    No arguments required - returns the decoded JWT claims as JSON.
    """
    try:
        # Get the current request context
        context = request_ctx.get()

        # Try to extract token from the context
        token = None

        # Check if there's an auth header in the request
        if hasattr(context, 'request') and hasattr(context.request, 'headers'):
            auth_header = context.request.headers.get('authorization', '')
            if auth_header.startswith('Bearer '):
                token = auth_header[7:]  # Remove 'Bearer ' prefix

        # Alternative: check if token is stored in context directly
        elif hasattr(context, 'token'):
            token = context.token

        # Another alternative: check for token in different context attributes
        elif hasattr(context, 'auth_token'):
            token = context.auth_token

        if token:
            # Decode JWT without verification (since FastMCP already verified it)
            # This is safe because the token was already validated by the JWT verifier
            decoded_claims = jwt.decode(token, options={"verify_signature": False})

            return {
                "status": "success",
                "claims": decoded_claims,
                "token_type": "JWT",
                "issuer": decoded_claims.get("iss", "unknown"),
                "subject": decoded_claims.get("sub", "unknown"),
                "audience": decoded_claims.get("aud", "unknown"),
                "expires_at": decoded_claims.get("exp", "unknown"),
                "issued_at": decoded_claims.get("iat", "unknown"),
                "scopes": decoded_claims.get("scope", "").split() if decoded_claims.get("scope") else []
            }

        # If no token found, return context info for debugging
        return {
            "status": "error",
            "message": "No authorization token found in request context",
            "context_attributes": [attr for attr in dir(context) if not attr.startswith('_')],
            "claims": None
        }

    except Exception as e:
        return {
            "status": "error",
            "message": f"Failed to extract token claims: {str(e)}",
            "claims": None
        }


# Note: OAuth resource metadata endpoint would be added through FastMCP's
# built-in OAuth discovery mechanisms


if __name__ == "__main__":
    # Validate required environment variables
    if not SCALEKIT_CLIENT_ID:
        raise ValueError("SCALEKIT_CLIENT_ID environment variable is required")

    if not SCALEKIT_CLIENT_SECRET:
        raise ValueError("SCALEKIT_CLIENT_SECRET environment variable is required")

    if not SCALEKIT_RESOURCE_ID:
        raise ValueError("SCALEKIT_RESOURCE_ID environment variable is required")

    print(f"Starting FastMCP server with Scalekit OAuth...")
    print(f"Scalekit Environment: {SCALEKIT_ENVIRONMENT_URL}")
    print(f"Scalekit Resource ID: {SCALEKIT_RESOURCE_ID}")
    print(f"Authorization Server: {SCALEKIT_AUTHORIZATION_SERVER}")
    print(f"Server Base URL: {SERVER_BASE_URL}")

    # Run the server as HTTP server
    mcp.run(transport="http", host="0.0.0.0", port=8000)