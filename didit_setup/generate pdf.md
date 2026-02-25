Generate PDF

# Generate PDF

The Generate PDF API allows you to generate a PDF report for a verification session.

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
    "/v3/session/{sessionId}/generate-pdf": {
      "get": {
        "summary": "Generate PDF",
        "description": "The Generate PDF API allows you to generate a PDF report for a verification session.",
        "operationId": "get_v1session{sessionId}generate-pdf",
        "responses": {
          "200": {
            "description": "",
            "content": {
              "application/json": {
                "examples": {
                  "Generated PDF": {
                    "summary": "Generated PDF",
                    "value": "{}"
                  }
                }
              }
            }
          }
        },
        "parameters": [
          {
            "in": "path",
            "name": "sessionId",
            "schema": {
              "type": "string"
            },
            "required": true
          },
          {
            "name": "x-api-key",
            "in": "header",
            "required": true,
            "description": "The API Key for your application. You can obtain it by following the [Quick Start Guide](/reference/quick-start#/).",
            "schema": {
              "type": "string",
              "default": ""
            }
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