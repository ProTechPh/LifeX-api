Update Status

# Update Status

The Update Status API allows you to update the status of a finished verification session programatically.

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
    "/v3/session/{sessionId}/update-status/": {
      "patch": {
        "summary": "Update Status",
        "description": "The Update Status API allows you to update the status of a finished verification session programatically.",
        "operationId": "patch_v1session{sessionId}update-status",
        "responses": {
          "200": {
            "description": "",
            "content": {
              "application/json": {
                "examples": {
                  "Example": {
                    "summary": "Example",
                    "value": {
                      "session_id": "11111111-2222-3333-4444-555555555555"
                    }
                  }
                }
              }
            }
          },
          "400": {
            "description": "Bad Request",
            "content": {
              "application/json": {
                "examples": {
                  "Invalid Status": {
                    "value": {
                      "detail": "Invalid status value. Must be 'Approved' or 'Declined'."
                    },
                    "summary": "Invalid Status"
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
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "properties": {
                  "new_status": {
                    "type": "string",
                    "description": "The new status to set for the session. Can be `Approved` or `Declined`.",
                    "enum": [
                      "Approved",
                      "Declined"
                    ],
                    "x-readme-id": "0.0"
                  },
                  "comment": {
                    "type": "string",
                    "description": "A comment explaining the reason for the status change. For example `Duplicated user`.",
                    "x-readme-id": "0.1"
                  }
                },
                "type": "object",
                "required": [
                  "new_status"
                ]
              }
            }
          }
        }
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