Share Session

# Share Session

Didit's Share KYC via API feature enables trusted partners to securely share user verification data. This is ideal for scenarios where a user is onboarded on one platform and needs to access a partner service, eliminating the need for the user to undergo the verification process again. This business-to-business sharing streamlines user experience across integrated services. Learn more at [Share KYC via API](/reference/share-kyc-via-api#/).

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
    "/v3/session/{sessionId}/share/": {
      "post": {
        "summary": "Share Session",
        "description": "Didit's Share KYC via API feature enables trusted partners to securely share user verification data. This is ideal for scenarios where a user is onboarded on one platform and needs to access a partner service, eliminating the need for the user to undergo the verification process again. This business-to-business sharing streamlines user experience across integrated services. Learn more at [Share KYC via API](/reference/share-kyc-via-api#/).",
        "operationId": "post_v1session{sessionId}share",
        "responses": {
          "200": {
            "description": "",
            "content": {
              "application/json": {
                "examples": {
                  "Example": {
                    "summary": "Example",
                    "value": {
                      "share_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzZXNzaW9uX2lkIjoiMjBiYjNjM2ItNjE0Ni00MzlmLTg0YTQtYmQzMGQwMGFjNmEyIiwiZnJvbV9hcHBsaWNhdGlvbl9pZCI6ImRiZDIwZTM0LTQyZTktNGYyYy1iYTkxLWNmMDc2MjAxNmY2NCIsImZvcl9hcHBsaWNhdGlvbl9pZCI6ImE1ZjNiY2EyLTQ2ZTItNDExZS05MGVmLWE1ODA5MDBhNTdlZSIsImlhdCI6MTc1MzYzMDY2NiwiZXhwIjoxNzUzNjM0MjY2fQ.JJ9pNE_hqZsOtbR0XYZIWw4JzidjdEl279iUrsIkhGE",
                      "for_application_id": "a5f3bca2-46e2-411e-90ef-a580900a57ee"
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
                  "Session Status": {
                    "value": "{\n\t\"detail\": 'Only finished sessions (\"Approved\", \"Declined\", \"In Review\") can be shared.'\n}",
                    "summary": "Session Status"
                  }
                }
              }
            }
          },
          "403": {
            "description": "Forbidden",
            "content": {
              "application/json": {
                "examples": {
                  "No Permission": {
                    "value": {
                      "detail": "You do not have permission to perform this action."
                    },
                    "summary": "No Permission"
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
                  "for_application_id": {
                    "type": "string",
                    "description": "The application ID to share the session with. You can find this in the settings of your application in the Business Console."
                  },
                  "ttl_in_seconds": {
                    "type": "integer",
                    "description": "The time to live for the share token in seconds. Minimum 60 seconds, maximum 86400 seconds (24 hours).",
                    "default": "3600"
                  }
                },
                "type": "object",
                "required": [
                  "for_application_id"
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