Import Shared Session

# Import Shared Session

The Import Shared Session API is used by partners to import shared verification sessions for Reusable KYC. Learn more at [Share KYC via API](/reference/share-kyc-via-api#/).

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
    "/v3/session/import-shared/": {
      "post": {
        "summary": "Import Shared Session",
        "description": "The Import Shared Session API is used by partners to import shared verification sessions for Reusable KYC. Learn more at [Share KYC via API](/reference/share-kyc-via-api#/).",
        "operationId": "post_v1sessionimport-shared",
        "responses": {
          "200": {
            "description": "",
            "content": {
              "application/json": {
                "examples": {
                  "Example": {
                    "summary": "Example",
                    "value": "{\n  \"session_id\": \"11111111-2222-3333-4444-555555555555\",\n  \"session_number\": 43762,\n  \"session_url\": \"https://verify.didit.me/session/11111111-2222-3333-4444-555555555555\",\n  \"status\": \"In Review\",\n  \"workflow_id\": \"11111111-2222-3333-4444-555555555555\",\n  \"features\": [\n    \"ID_VERIFICATION\",\n    \"LIVENESS\",\n    \"FACE_MATCH\",\n  ],\n  \"vendor_data\": \"11111111-1111-1111-1111-111111111111\",\n  \"metadata\": {\n    \"user_type\": \"premium\",\n    \"account_id\": \"ABC123\"\n  },\n  \"expected_details\": {\n    \"first_name\": \"Carmen\",\n    \"last_name\": \"Española Española\"\n  },\n  \"contact_details\": {\n    \"email\": \"carmen@example.com\",\n    \"email_lang\": \"es\"\n  },\n  \"callback\": \"https://verify.didit.me/\",\n  \"id_verification\": {\n    \"status\": \"Approved\",\n    \"document_type\": \"Identity Card\",\n    \"document_number\": \"CAA000000\",\n    \"personal_number\": \"99999999R\",\n    \"portrait_image\": \"https://example.com/portrait.jpg\",\n    \"front_image\": \"https://example.com/front.jpg\",\n    \"front_video\": \"https://example.com/front.mp4\",\n    \"back_image\": \"https://example.com/back.jpg\",\n    \"back_video\": \"https://example.com/back.mp4\",\n    \"full_front_image\": \"https://example.com/full_front.jpg\",\n    \"full_back_image\": \"https://example.com/full_back.jpg\",\n    \"date_of_birth\": \"1980-01-01\",\n    \"age\": 45,\n    \"expiration_date\": \"2031-06-02\",\n    \"date_of_issue\": \"2021-06-02\",\n    \"issuing_state\": \"ESP\",\n    \"issuing_state_name\": \"Spain\",\n    \"first_name\": \"Carmen\",\n    \"last_name\": \"Española Española\",\n    \"full_name\": \"Carmen Española Española\",\n    \"gender\": \"F\",\n    \"address\": \"Avda de Madrid 34, Madrid, Madrid\",\n    \"formatted_address\": \"Avda de Madrid 34, Madrid, Madrid 28822, Spain\",\n    \"place_of_birth\": \"Madrid\",\n    \"marital_status\": \"Single\",\n    \"nationality\": \"ESP\",\n    \"extra_fields\": {\n      \"dl_categories\": [],\n      \"blood_group\": null\n    },\n    \"parsed_address\": {\n      \"id\": \"7c6280a2-fb6a-4258-93d5-2ac987cbc6ba\",\n      \"address_type\": \"Avda\",\n      \"city\": \"Madrid\",\n      \"label\": \"Spain ID Card Address\",\n      \"region\": \"Madrid\",\n      \"street_1\": \"Avda de Madrid 34\",\n      \"street_2\": null,\n      \"postal_code\": \"28822\",\n      \"raw_results\": {\n        \"geometry\": {\n          \"location\": {\n            \"lat\": 37.4222804,\n            \"lng\": -122.0843428\n          },\n          \"location_type\": \"ROOFTOP\",\n          \"viewport\": {\n            \"northeast\": {\n              \"lat\": 37.4237349802915,\n              \"lng\": -122.083183169709\n            },\n            \"southwest\": {\n              \"lat\": 37.4210370197085,\n              \"lng\": -122.085881130292\n            }\n          }\n        }\n      }\n    },\n    \"extra_files\": [\n      \"https://example.com/extra_id_verification.jpg\"\n    ],\n    \"warnings\": [\n      {\n        \"risk\": \"QR_NOT_DETECTED\",\n        \"additional_data\": null,\n        \"log_type\": \"information\",\n        \"short_description\": \"QR not detected\",\n        \"long_description\": \"The system couldn't find or read the QR code on the document, which is necessary for document verification. This could be due to poor image quality or an unsupported document type.\"\n      }\n    ]\n  },\n  \"nfc\": null,\n  \"liveness\": {\n      \"status\": \"Approved\",\n      \"method\": \"ACTIVE_3D\",\n      \"score\": 89.92,\n      \"reference_image\": \"https://example.com/reference.jpg\",\n      \"video_url\": \"https://example.com/video.mp4\",\n      \"age_estimation\": 24.3,\n      \"warnings\": [\n        {\n          \"risk\": \"LOW_LIVENESS_SCORE\",\n          \"additional_data\": null,\n          \"log_type\": \"information\",\n          \"short_description\": \"Low liveness score\",\n          \"long_description\": \"The liveness check resulted in a low score, indicating potential use of non-live facial representations or poor-quality biometric data.\"\n        }\n      ]\n    },\n  \"face_match\": {\n      \"status\": \"In Review\",\n      \"score\": 65.43,\n      \"source_image\": \"https://example.com/source-image.jpg\",\n      \"target_image\": \"https://example.com/target-image.jpg\",\n      \"warnings\": [\n        {\n          \"risk\": \"LOW_FACE_MATCH_SIMILARITY\",\n          \"additional_data\": null,\n          \"log_type\": \"warning\",\n          \"short_description\": \"Low face match similarity\",\n          \"long_description\": \"The facial features of the provided image don't closely match the reference image, suggesting a potential identity mismatch.\"\n        }\n      ]\n    },\n  \"phone\": null,\n  \"poa\": null,\n  \"aml\": null,\n  \"ip_analysis\": null,\n  \"reviews\": [\n      {\n        \"user\": \"compliance@example.com\",\n        \"new_status\": \"Declined\",\n        \"comment\": \"Possible match found in AML screening\",\n        \"created_at\": \"2024-07-18T13:29:00.366811Z\"\n      }\n    ],\n  \"created_at\": \"2024-07-24T08:54:25.443172Z\"\n}"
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
                  "Invalid Share Token": {
                    "value": {
                      "share_token": [
                        "Invalid share token."
                      ]
                    },
                    "summary": "Invalid Share Token"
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
                  "share_token": {
                    "type": "string",
                    "description": "The share token to import the session with."
                  },
                  "trust_review": {
                    "type": "boolean",
                    "description": "Whether to trust the review of the session to be imported. If true, the session will be imported as is, otherwise the session will be set to 'In Review' so it can be reviewed by the application."
                  },
                  "workflow_id": {
                    "type": "string",
                    "description": "The workflow ID to import the session with."
                  },
                  "vendor_data": {
                    "type": "string",
                    "description": "Sets your own user vendor_data for the imported verification session."
                  }
                },
                "type": "object",
                "required": [
                  "share_token",
                  "trust_review",
                  "workflow_id"
                ]
              }
            }
          }
        },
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