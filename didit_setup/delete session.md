Delete Session

# Delete Session

The Delete Session API allows you to delete a verification session with all their data associated.

# OpenAPI definition

```json
{
  "openapi": "3.0.0",
  "info": {
    "version": "1.0.0",
    "title": "Sessions"
  },
  "servers": [
    {
      "url": "https://verification.didit.me"
    }
  ],
  "paths": {
    "/v3/session/{sessionId}/delete/": {
      "delete": {
        "summary": "Delete Session",
        "description": "The Delete Session API allows you to delete a verification session with all their data associated.",
        "operationId": "delete_v1session{sessionId}",
        "responses": {
          "204": {
            "description": "No Content",
            "content": {
              "application/json": {
                "examples": {
                  "No Content": {
                    "value": "{}",
                    "summary": "No Content"
                  }
                }
              }
            }
          },
          "404": {
            "description": "Not Found",
            "content": {
              "application/json": {
                "examples": {
                  "Not Found": {
                    "value": "{}",
                    "summary": "Not Found"
                  }
                }
              }
            }
          }
        },
        "parameters": [
          {
            "name": "x-api-key",
            "in": "header",
            "required": true,
            "description": "The API Key for your application. You can obtain it by following the [Quick Start Guide](/reference/quick-start#/).",
            "schema": {
              "type": "string",
              "default": ""
            }
          },
          {
            "in": "path",
            "name": "sessionId",
            "schema": {
              "type": "string"
            },
            "required": true
          }
        ],
        "security": [
          {
            "ApiKeyAuth": []
          }
        ]
      }
    }
  },
  "components": {
    "securitySchemes": {
      "ApiKeyAuth": {
        "type": "apiKey",
        "in": "header",
        "name": "x-api-key"
      }
    }
  }
}
```