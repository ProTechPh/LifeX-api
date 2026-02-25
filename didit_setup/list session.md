List Sessions

# List Sessions

The List Sessions API retrieves a list of verification session results for your application. You can filter the results using optional query parameters, such as `vendor_data`, to narrow down the sessions returned.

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
    "/v3/sessions": {
      "get": {
        "summary": "List Sessions",
        "description": "The List Sessions API retrieves a list of verification session results for your application. You can filter the results using optional query parameters, such as `vendor_data`, to narrow down the sessions returned.",
        "operationId": "get_organizations{org_id}application{app_id}sessions",
        "responses": {
          "200": {
            "description": "",
            "content": {
              "application/json": {
                "examples": {
                  "Example": {
                    "summary": "Example",
                    "value": {
                      "count": 2,
                      "next": null,
                      "previous": null,
                      "results": [
                        {
                          "session_id": "5b3720ed-d429-42ef-b67f-37ea805f48ee",
                          "session_number": 720,
                          "session_url": "https://verify.didit.me/example",
                          "portrait_image": "https://example.com/portrait",
                          "document_type": "ID",
                          "full_name": "Alejandro Rosas",
                          "country": "ESP",
                          "status": "Approved",
                          "vendor_data": "user-1",
                          "created_at": "2025-06-09T12:26:54.328364Z",
                          "features": [
                            {
                              "feature": "ID_VERIFICATION",
                              "status": "Approved"
                            },
                            {
                              "feature": "LIVENESS",
                              "status": "Approved"
                            },
                            {
                              "feature": "FACE_MATCH",
                              "status": "Approved"
                            },
                            {
                              "feature": "IP_ANALYSIS",
                              "status": "Approved"
                            }
                          ],
                          "phone_number": {
                            "number": "+14155552671",
                            "is_verified": true
                          },
                          "email_address": {
                            "email": "test@example.com",
                            "is_verified": true
                          }
                        },
                        {
                          "session_id": "6c8f0c7a-e872-4a6d-9703-489b6a7e17ec",
                          "session_number": 19,
                          "session_url": "https://verify.didit.me/example",
                          "portrait_image": "https://example.com/portrait",
                          "document_type": "P",
                          "full_name": "John Doe",
                          "country": "USA",
                          "status": "Declined",
                          "vendor_data": "user-1",
                          "created_at": "2025-06-09T08:02:23.343053Z",
                          "features": [
                            {
                              "feature": "ID_VERIFICATION",
                              "status": "Declined"
                            },
                            {
                              "feature": "LIVENESS",
                              "status": "Approved"
                            },
                            {
                              "feature": "FACE_MATCH",
                              "status": "Approved"
                            },
                            {
                              "feature": "IP_ANALYSIS",
                              "status": "Approved"
                            }
                          ],
                          "phone_number": {
                            "number": "+14155552671",
                            "is_verified": true
                          },
                          "email_address": {
                            "email": "test@example.com",
                            "is_verified": true
                          }
                        }
                      ]
                    }
                  }
                },
                "schema": {
                  "type": "object",
                  "properties": {
                    "count": {
                      "type": "integer",
                      "example": 2
                    },
                    "next": {
                      "type": "string",
                      "example": null
                    },
                    "previous": {
                      "type": "string",
                      "example": null
                    },
                    "results": {
                      "type": "array",
                      "items": {
                        "type": "object",
                        "properties": {
                          "session_id": {
                            "type": "string",
                            "format": "uuid",
                            "example": "5b3720ed-d429-42ef-b67f-37ea805f48ee"
                          },
                          "session_number": {
                            "type": "integer",
                            "example": 720
                          },
                          "portrait_image": {
                            "type": "string",
                            "example": "https://example.com/portrait"
                          },
                          "document_type": {
                            "type": "string",
                            "example": "ID"
                          },
                          "full_name": {
                            "type": "string",
                            "example": "Alejandro Rosas"
                          },
                          "country": {
                            "type": "string",
                            "example": "ESP"
                          },
                          "status": {
                            "type": "string",
                            "example": "Approved"
                          },
                          "vendor_data": {
                            "type": "string",
                            "example": "user-1"
                          },
                          "created_at": {
                            "type": "string",
                            "format": "date-time",
                            "example": "2025-06-09T12:26:54.328364Z"
                          },
                          "features": {
                            "type": "array",
                            "items": {
                              "type": "object",
                              "properties": {
                                "feature": {
                                  "type": "string",
                                  "example": "ID_VERIFICATION"
                                },
                                "status": {
                                  "type": "string",
                                  "example": "Approved"
                                }
                              }
                            }
                          },
                          "phone_number": {
                            "type": "object",
                            "nullable": true,
                            "properties": {
                              "number": {
                                "type": "string",
                                "example": "+14155552671"
                              },
                              "is_verified": {
                                "type": "boolean",
                                "example": true
                              }
                            }
                          },
                          "email_address": {
                            "type": "object",
                            "nullable": true,
                            "properties": {
                              "email": {
                                "type": "string",
                                "example": "test@example.com"
                              },
                              "is_verified": {
                                "type": "boolean",
                                "example": true
                              }
                            }
                          }
                        }
                      }
                    }
                  }
                }
              }
            }
          }
        },
        "parameters": [
          {
            "name": "vendor_data",
            "in": "query",
            "required": false,
            "description": "A unique identifier for the vendor or user, such as a UUID or email. This field enables proper session tracking and user data aggregation across multiple verification sessions.",
            "schema": {
              "type": "string",
              "default": ""
            }
          },
          {
            "name": "country",
            "in": "query",
            "required": false,
            "description": "ISO 3166-1 alpha-3 country code representing the country of the country of the applicant's ID document, which may differ from nationality. For example, `GBR`.",
            "schema": {
              "type": "string",
              "default": ""
            }
          },
          {
            "name": "status",
            "in": "query",
            "required": false,
            "description": "The status of the verification session. For a complete list of possible verification statuses, refer to the [Verification Statuses](/reference/verification-statuses/) page.",
            "schema": {
              "type": "string",
              "default": ""
            }
          },
          {
            "name": "workflow_id",
            "in": "query",
            "required": false,
            "description": "The identifier of the verification workflow to filter sessions by. You can find this ID on the Workflows page in the Console.",
            "schema": {
              "type": "string",
              "default": ""
            }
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
          },
          {
            "name": "offset",
            "in": "query",
            "required": false,
            "description": "The number of items to skip before starting to return results.",
            "schema": {
              "type": "string",
              "default": "0"
            }
          },
          {
            "name": "limit",
            "in": "query",
            "required": false,
            "description": "The maximum number of items to return in the response.",
            "schema": {
              "type": "string",
              "default": "20"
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