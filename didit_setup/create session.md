Create Session

# Create Session

The Create Session API allows you to generate a URL for a specific workflow where your users can start verifying their identity.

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
    "/v3/session/": {
      "post": {
        "summary": "Create Session",
        "description": "The Create Session API allows you to generate a URL for a specific workflow where your users can start verifying their identity.",
        "operationId": "post_v2session",
        "responses": {
          "201": {
            "description": "Created",
            "content": {
              "application/json": {
                "examples": {
                  "Example": {
                    "value": {
                      "session_id": "11111111-2222-3333-4444-555555555555",
                      "session_number": 1234,
                      "session_token": "abcdef123456",
                      "vendor_data": "user-123",
                      "metadata": {
                        "user_type": "premium",
                        "account_id": "ABC123"
                      },
                      "status": "Not Started",
                      "workflow_id": "11111111-2222-3333-4444-555555555555",
                      "callback": "https://example.com/verification/callback",
                      "url": "https://verify.didit.me/session/abcdef123456"
                    },
                    "summary": "Example"
                  }
                },
                "schema": {
                  "type": "object",
                  "properties": {
                    "session_id": {
                      "type": "string",
                      "format": "uuid",
                      "description": "Unique identifier for the session."
                    },
                    "session_number": {
                      "type": "integer",
                      "description": "Sequential number assigned to the session."
                    },
                    "session_token": {
                      "type": "string",
                      "description": "Token used to access the verification flow URL."
                    },
                    "vendor_data": {
                      "type": "string",
                      "description": "Identifier provided by the vendor for tracking."
                    },
                    "metadata": {
                      "type": "object",
                      "description": "Additional data associated with the session.",
                      "properties": {
                        "user_type": {
                          "type": "string"
                        },
                        "account_id": {
                          "type": "string"
                        }
                      }
                    },
                    "status": {
                      "type": "string",
                      "description": "Current status of the verification session."
                    },
                    "workflow_id": {
                      "type": "string",
                      "format": "uuid",
                      "description": "Identifier of the workflow used for the session."
                    },
                    "callback": {
                      "type": "string",
                      "format": "uri",
                      "description": "Callback URL to redirect the user after completion."
                    },
                    "url": {
                      "type": "string",
                      "format": "uri",
                      "description": "URL for the user to complete the verification flow."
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
                  "Paid Plan": {
                    "value": {
                      "detail": "You don't have enough credits to perform this request. Please top up at https://business.didit.me"
                    },
                    "summary": "Paid Plan"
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
          },
          "429": {
            "description": "Too Many Requests",
            "headers": {
              "Retry-After": {
                "description": "Seconds until a new session creation request is accepted.",
                "schema": {
                  "type": "integer",
                  "minimum": 0
                }
              },
              "X-RateLimit-Limit": {
                "description": "Maximum allowed session creations per minute for the current workflow tier (free or paid).",
                "schema": {
                  "type": "integer"
                }
              },
              "X-RateLimit-Remaining": {
                "description": "Remaining session creations before throttling resets.",
                "schema": {
                  "type": "integer",
                  "minimum": 0
                }
              },
              "X-RateLimit-Reset": {
                "description": "UTC epoch seconds when the rate limit window resets.",
                "schema": {
                  "type": "integer",
                  "minimum": 0
                }
              }
            },
            "content": {
              "application/json": {
                "schema": {
                  "type": "object",
                  "properties": {
                    "detail": {
                      "type": "string",
                      "description": "Human readable explanation describing the current rate limit and when it becomes available again."
                    }
                  }
                },
                "examples": {
                  "Free Tier Limit": {
                    "summary": "Free workflow limit exceeded",
                    "value": {
                      "detail": "Free session creation rate limit exceeded. You can make up to 10 requests per minute per application. Expected available in 42 seconds."
                    }
                  },
                  "Paid Tier Limit": {
                    "summary": "Paid workflow limit exceeded",
                    "value": {
                      "detail": "Paid session creation rate limit exceeded. You can make up to 600 requests per minute per application. Expected available in 12 seconds."
                    }
                  }
                }
              }
            }
          }
        },
        "security": [
          {
            "ApiKeyAuth": []
          }
        ],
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
          }
        ],
        "requestBody": {
          "content": {
            "application/json": {
              "schema": {
                "properties": {
                  "workflow_id": {
                    "type": "string",
                    "description": "The verification workflow to use. You can check how to create a custom workflow and obtain the workflow_id in the [Workflows](/reference/workflows-dashboard/) page.",
                    "x-readme-id": "0.0"
                  },
                  "vendor_data": {
                    "type": "string",
                    "description": "A unique identifier for the vendor or user, such as a UUID or email. This field enables proper session tracking and user data aggregation across multiple verification sessions.",
                    "x-readme-id": "0.1"
                  },
                  "callback": {
                    "type": "string",
                    "description": "URL to redirect the user after verification completes. Didit automatically appends `verificationSessionId` and `status` (Approved, Declined, In Review) as query parameters.",
                    "x-readme-id": "0.2"
                  },
                  "callback_method": {
                    "type": "string",
                    "description": "Determines which device should handle the redirect to the provided callback URL. Use `initiator` to redirect only the device that started the flow, `completer` for the device that finishes it, or `both` to allow either device to trigger the callback. If you ever notice the callback not triggering reliably, we recommend setting this value to `both`.",
                    "enum": [
                      "initiator",
                      "completer",
                      "both"
                    ],
                    "default": "initiator",
                    "x-readme-id": "0.3"
                  },
                  "metadata": {
                    "type": "string",
                    "description": "Additional data to store with the session not displayed to the user. For example: `{\"user_type\": \"premium\", \"account_id\": \"ABC123\"}`.",
                    "x-readme-id": "0.4"
                  },
                  "language": {
                    "type": "string",
                    "description": "Language code (ISO 639-1) for the verification process interface. Controls the language displayed to the end user during verification. If not provided, the browser's language will be automatically detected and used. Check all the supported languages [here](/reference/supported-languages).",
                    "nullable": true,
                    "enum": [
                      "en",
                      "ar",
                      "bg",
                      "bn",
                      "ca",
                      "cnr",
                      "cs",
                      "da",
                      "de",
                      "el",
                      "es",
                      "et",
                      "fa",
                      "fi",
                      "fr",
                      "he",
                      "hi",
                      "hr",
                      "hu",
                      "hy",
                      "id",
                      "it",
                      "ja",
                      "ka",
                      "ko",
                      "lt",
                      "lv",
                      "mk",
                      "ms",
                      "nl",
                      "no",
                      "pl",
                      "pt-BR",
                      "pt",
                      "ro",
                      "ru",
                      "sk",
                      "sl",
                      "so",
                      "sr",
                      "sv",
                      "th",
                      "tr",
                      "uk",
                      "uz",
                      "vi",
                      "zh-CN",
                      "zh-TW",
                      "zh"
                    ],
                    "x-readme-id": "0.5"
                  },
                  "contact_details": {
                    "type": "object",
                    "description": "User contact information that can be used for notifications, prefilling verification forms, and phone verification. This includes email address, preferred language for communications, and phone number.",
                    "properties": {
                      "email": {
                        "type": "string",
                        "description": "Email address of the user (e.g., \"john.doe@example.com\") that will be used during the [Email Verification](/reference/email-verification-core-technology/) step. If not provided, the user must provide it during the verification flow.",
                        "x-readme-id": "1.0"
                      },
                      "send_notification_emails": {
                        "type": "boolean",
                        "default": false,
                        "description": "If true, sends verification status notifications for sessions requiring manual review to the provided email address (e.g., from 'In Review' to 'Approved' or 'Declined'). This helps users return to your application once their verification is complete. If you have white-label activated for the session, the email sent will be white-labeled.",
                        "x-readme-id": "1.1"
                      },
                      "email_lang": {
                        "type": "string",
                        "default": "en",
                        "description": "Language code (ISO 639-1) for email notifications. Controls the language of all email communications (e.g., \"en\", \"es\", \"fr\"). All the supported languages can be found [here](/reference/supported-languages)",
                        "enum": [
                          "en",
                          "ar",
                          "bg",
                          "bn",
                          "ca",
                          "cnr",
                          "cs",
                          "da",
                          "de",
                          "el",
                          "es",
                          "et",
                          "fa",
                          "fi",
                          "fr",
                          "he",
                          "hi",
                          "hr",
                          "hu",
                          "hy",
                          "id",
                          "it",
                          "ja",
                          "ka",
                          "ko",
                          "lt",
                          "lv",
                          "mk",
                          "ms",
                          "nl",
                          "no",
                          "pl",
                          "pt-BR",
                          "pt",
                          "ro",
                          "ru",
                          "sk",
                          "sl",
                          "so",
                          "sr",
                          "sv",
                          "th",
                          "tr",
                          "uk",
                          "uz",
                          "vi",
                          "zh-CN",
                          "zh-TW",
                          "zh"
                        ],
                        "x-readme-id": "1.2"
                      },
                      "phone": {
                        "type": "string",
                        "description": "Phone number in E.164 format (e.g., \"+14155552671\") that will be used during the [Phone Verification](/reference/phone-verification-core-technology/) step. If not provided, the user must provide it during the verification flow. **Important:** This phone number is only enforced if it is a valid E.164 phone number. If the provided number is invalid or cannot be parsed, it will be ignored and the user will be able to input any valid phone number during the Phone Verification step.",
                        "x-readme-id": "1.3"
                      }
                    },
                    "x-readme-id": "0.4"
                  },
                  "expected_details": {
                    "type": "object",
                    "description": "Expected user details for cross-validation with extracted verification data.",
                    "properties": {
                      "first_name": {
                        "type": "string",
                        "description": "User's first name. For example, `John`. The matching uses fuzzy comparison, and you can tune the strictness by configuring the name match score threshold in the Console for both ID Document and Proof of Address workflows.",
                        "x-readme-id": "1.0"
                      },
                      "last_name": {
                        "type": "string",
                        "description": "User's last name. For example, `Doe`. The matching uses fuzzy comparison, and you can tune the strictness by configuring the name match score threshold in the Console for both ID Document and Proof of Address workflows.",
                        "x-readme-id": "1.1"
                      },
                      "date_of_birth": {
                        "type": "string",
                        "format": "date",
                        "description": "User's date of birth with format: YYYY-MM-DD. For example, `1990-05-15`.",
                        "x-readme-id": "1.2"
                      },
                      "gender": {
                        "type": "string",
                        "nullable": true,
                        "enum": [
                          "M",
                          "F"
                        ],
                        "default": null,
                        "description": "User's gender. Must be either 'M', 'F', or null.",
                        "x-readme-id": "1.3"
                      },
                      "nationality": {
                        "type": "string",
                        "description": "ISO 3166-1 alpha-3 country code representing the applicant's country of origin. For example, `USA`.",
                        "x-readme-id": "1.4"
                      },
                      "country": {
                        "type": "string",
                        "description": "ISO 3166-1 alpha-3 country code representing the country of the Proof of Address document, or the country of the applicant's ID document, which may differ from nationality. For example, `GBR`.",
                        "x-readme-id": "1.5"
                      },
                      "address": {
                        "type": "string",
                        "description": "The address in a human readable format, including as much information as possible. For example, `123 Main St, San Francisco, CA 94105, USA`.",
                        "x-readme-id": "1.6"
                      },
                      "identification_number": {
                        "type": "string",
                        "description": "The user's document number, personal number, or tax number. For example, `123456789`.",
                        "x-readme-id": "1.7"
                      },
                      "ip_address": {
                        "type": "string",
                        "format": "ipv4",
                        "description": "Expected IP address for the session. If the actual IP address differs from this value, a warning will be logged. For example, `192.168.1.100`.",
                        "x-readme-id": "1.8"
                      }
                    },
                    "x-readme-id": "0.5"
                  },
                  "portrait_image": {
                    "type": "string",
                    "description": "A Base64 encoded portrait image of the user's face, with a maximum size of 1MB. This image is only required for `Biometric Authentication` workflow types that have face match active to perform facial matching against the face captured during the liveness check.",
                    "x-readme-id": "0.6"
                  }
                },
                "type": "object",
                "required": [
                  "workflow_id"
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