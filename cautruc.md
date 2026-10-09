lab_management/
│
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── app/
│   │   │   ├── providers/
│   │   │   │   ├── AppProviders.tsx
│   │   │   │   ├── QueryProvider.tsx
│   │   │   │   └── ThemeProvider.tsx
│   │   │   ├── router/
│   │   │   │   ├── index.tsx
│   │   │   │   ├── routes.tsx
│   │   │   │   └── guards/
│   │   │   │       ├── AuthGuard.tsx
│   │   │   │       └── PermissionGuard.tsx
│   │   │   ├── layouts/
│   │   │   │   ├── MainLayout.tsx
│   │   │   │   ├── AuthLayout.tsx
│   │   │   │   └── ErrorLayout.tsx
│   │   │   └── config/
│   │   │       ├── env.ts
│   │   │       └── app.config.ts
│   │   │
│   │   ├── features/
│   │   │   ├── auth/
│   │   │   ├── users/
│   │   │   ├── roles-permissions/
│   │   │   ├── organization/
│   │   │   ├── labs/
│   │   │   ├── equipment-categories/
│   │   │   ├── suppliers/
│   │   │   ├── equipments/
│   │   │   ├── locations/
│   │   │   ├── room-bookings/
│   │   │   ├── borrowings/
│   │   │   ├── returns/
│   │   │   ├── incidents/
│   │   │   ├── maintenance/
│   │   │   ├── notifications/
│   │   │   ├── audit-logs/
│   │   │   ├── dashboard/
│   │   │   └── reports/
│   │   │
│   │   ├── shared/
│   │   │   ├── api/
│   │   │   │   ├── httpClient.ts
│   │   │   │   ├── api.types.ts
│   │   │   │   └── apiError.ts
│   │   │   ├── components/
│   │   │   │   ├── DataTable/
│   │   │   │   ├── PageHeader/
│   │   │   │   ├── ConfirmDialog/
│   │   │   │   ├── StatusTag/
│   │   │   │   └── EmptyState/
│   │   │   ├── hooks/
│   │   │   ├── utils/
│   │   │   ├── constants/
│   │   │   ├── types/
│   │   │   └── validators/
│   │   │
│   │   ├── assets/
│   │   ├── styles/
│   │   ├── main.tsx
│   │   └── vite-env.d.ts
│   │
│   ├── tests/
│   │   ├── e2e/
│   │   └── fixtures/
│   ├── .env.example
│   ├── package.json
│   ├── tsconfig.json
│   ├── vite.config.ts
│   ├── eslint.config.js
│   └── README.md
│
├── backend/
│   ├── manage.py
│   ├── requirements/
│   │   ├── base.txt
│   │   ├── development.txt
│   │   └── production.txt
│   │
│   ├── config/
│   │   ├── settings/
│   │   │   ├── __init__.py
│   │   │   ├── base.py
│   │   │   ├── development.py
│   │   │   ├── testing.py
│   │   │   └── production.py
│   │   ├── urls.py
│   │   ├── api_urls.py
│   │   ├── asgi.py
│   │   └── wsgi.py
│   │
│   ├── apps/
│   │   ├── identity/
│   │   ├── organization/
│   │   ├── laboratories/
│   │   ├── equipment_catalog/
│   │   ├── equipment_inventory/
│   │   ├── room_bookings/
│   │   ├── borrowings/
│   │   ├── returns/
│   │   ├── incidents/
│   │   ├── maintenance/
│   │   ├── notifications/
│   │   ├── audit/
│   │   ├── dashboard/
│   │   └── reports/
│   │
│   ├── common/
│   │   ├── api/
│   │   │   ├── pagination.py
│   │   │   ├── exception_handler.py
│   │   │   └── response.py
│   │   ├── auth/
│   │   ├── permissions/
│   │   ├── middleware/
│   │   ├── validators/
│   │   ├── exceptions/
│   │   ├── logging/
│   │   └── utils/
│   │
│   ├── integrations/
│   │   ├── email/
│   │   ├── storage/
│   │   └── export/
│   │
│   ├── tests/
│   │   ├── unit/
│   │   ├── integration/
│   │   ├── api/
│   │   ├── security/
│   │   └── factories/
│   │
│   ├── scripts/
│   ├── .env.example
│   └── README.md
│
├── database/
│   ├── schema/
│   ├── seed/
│   ├── views/
│   ├── procedures/
│   ├── triggers/
│   ├── migrations/
│   ├── verification/
│   └── README.md
│
├── docs/
│   ├── requirements/
│   ├── architecture/
│   ├── database/
│   ├── api/
│   ├── security/
│   ├── testing/
│   ├── deployment/
│   └── diagrams/
│
├── infrastructure/
│   ├── docker/
│   │   ├── Dockerfile.backend
│   │   ├── Dockerfile.frontend
│   │   └── nginx.conf
│   ├── compose.yaml
│   └── scripts/
│
├── .github/
│   └── workflows/
│       ├── backend-ci.yml
│       └── frontend-ci.yml
│
├── .editorconfig
├── .gitignore
├── .env.example
├── Makefile
└── README.md

backend/apps/borrowings/
│
├── __init__.py
├── apps.py
├── admin.py
├── models.py
├── urls.py
├── api/
│   └── v1/
│       ├── __init__.py
│       ├── serializers.py
│       ├── views.py
│       ├── filters.py
│       └── urls.py
│
├── domain/
│   ├── entities.py
│   ├── policies.py
│   ├── exceptions.py
│   └── services.py
│
├── application/
│   ├── commands/
│   │   ├── create_borrowing.py
│   │   ├── approve_borrowing.py
│   │   └── cancel_borrowing.py
│   ├── queries/
│   │   ├── get_borrowing.py
│   │   └── list_borrowings.py
│   └── dto.py
│
├── infrastructure/
│   └── repositories.py
│
├── tests/
│   ├── test_domain.py
│   ├── test_services.py
│   └── test_api.py
│
└── README.md
