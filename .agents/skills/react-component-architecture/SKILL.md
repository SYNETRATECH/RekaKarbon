---
name: react-component-architecture
description: >
  Component design patterns and frontend architecture conventions for RekaKarbon (apps/frontend/).
  Covers Zustand state management, Repository Pattern layer isolation, right-drawer navigation,
  Tailwind CSS v4 color tokens & gradients, geodetic spatial calculations, and error-prevention UX patterns.
---

# React Component Architecture (RekaKarbon Client)

Use this skill when creating new components, refactoring existing ones, building custom hooks, or organizing types and repositories in RekaKarbon (`apps/frontend/`).

---

## 1 — Core Architecture & Layer Isolation

### 1.1 Architecture Flow

```
View layer (apps/frontend/src/components/, apps/frontend/src/routes/)
  ↓ consumes state & actions
Zustand Global Store (apps/frontend/src/store/useCarbonStore.ts)
  ↓ calls asynchronously
Repository Layer (apps/frontend/src/repositories/<feature>.repository.ts)
  ↓ branches via VITE_USE_MOCK_DATA
Mock Data (apps/frontend/src/lib/mock/<feature>.ts) OR API Client (apps/frontend/src/lib/api.ts)
```

> **CRITICAL RULE (`test:arch`):** View components (`components/`, `routes/`) MUST NOT import directly from `apps/frontend/src/lib/mock/`. All data access must pass through Zustand Store → Repository interfaces.

---

## 2 — UI & Layout Conventions

### 2.1 Navigation Architecture Rules

- **Authenticated Portals (`/kth`, `/emitter`, `/regulator`, `/auditor`)**: Managed by [`PortalLayout.tsx`](../../../apps/frontend/src/components/layout/PortalLayout.tsx) with a responsive, role-isolated [`PortalSidebar.tsx`](../../../apps/frontend/src/components/layout/PortalSidebar.tsx).
- **Public Map View (`/_index`)**: Uses the full-screen canvas layout with the sliding right drawer component ([`RightDrawer.tsx`](../../../apps/frontend/src/components/RightDrawer.tsx)) triggered by top-right control buttons.

### 2.2 Color Tokens & Primary Gradient

- **Primary Green Gradient**: Primary action buttons, primary titles, and hero backgrounds MUST use the 12-step primary gradient.
  - Background: `.bg-primary-gradient`
  - Text: `.text-primary-gradient`
  - Solid Primary fallback / text / border: `var(--color-primary)` (`#033C2E`). Do **NOT** use `#003E29`.
- **Secondary Tokens**:
  - Tech Mint: `#00C48C`
  - Warning Red: `#EF4444` (for destructive / burning / high-risk actions)
  - Warning Orange: `#F59E0B` (for warnings & pending state)

### 2.3 Risk-Prevention Controls

- Any high-risk user action (e.g. burning tokens, offset execution, audit modification) **MUST**:
  1. Use explicit warning styling (Red `#EF4444` or Orange `#F59E0B`).
  2. Require a visual confirmation step (dialog modal or double-step click) to prevent accidental execution.

---

## 3 — Map & Geodetic Spatial Data

- All map and spatial area calculations in RekaKarbon modules MUST utilize standardized geodetic helper functions in [`geodetics.ts`](../../../apps/frontend/src/utils/geodetics.ts).
- Direct, unstandardized Euclidean/flat formulas for geographic spatial area computations are forbidden to prevent numerical data drift.

---

## 4 — 4-Step Repository Pattern Workflow

When creating or updating feature data in RekaKarbon:

1. **Define Type Interface** (`apps/frontend/src/types/<feature>.ts`):
   ```ts
   export interface CarbonFeatureData {
     id: string;
     title: string;
     metricValue: number;
   }
   ```
2. **Define Mock Data** (`apps/frontend/src/lib/mock/<feature>.ts`):
   ```ts
   import type { CarbonFeatureData } from '../types';
   export const MOCK_CARBON_FEATURE: CarbonFeatureData[] = [
     { id: '1', title: 'Hutan Konservasi A', metricValue: 450 },
   ];
   ```
3. **Define Repository** (`apps/frontend/src/repositories/<feature>.repository.ts`):
   ```ts
   import type { CarbonFeatureData } from '../types';
   import { MOCK_CARBON_FEATURE } from '../lib/mock/<feature>';
   import { api } from '../lib/api';

   const useMock = import.meta.env.VITE_USE_MOCK_DATA !== 'false';

   export interface FeatureRepository {
     getFeatureData(): Promise<CarbonFeatureData[]>;
   }

   class MockFeatureRepository implements FeatureRepository {
     async getFeatureData(): Promise<CarbonFeatureData[]> {
       return MOCK_CARBON_FEATURE;
     }
   }

   class ApiFeatureRepository implements FeatureRepository {
     async getFeatureData(): Promise<CarbonFeatureData[]> {
       return api.get<CarbonFeatureData[]>('/feature');
     }
   }

   export const featureRepository: FeatureRepository = useMock
     ? new MockFeatureRepository()
     : new ApiFeatureRepository();
   ```
4. **Connect to Zustand Store** (`apps/frontend/src/store/useCarbonStore.js`):
   ```js
   import { featureRepository } from '../repositories';

   // Inside store actions:
   fetchFeatureData: async () => {
     const data = await featureRepository.getFeatureData();
     set({ featureData: data });
   };
   ```

---

## 5 — Data Formatting & Utility Conventions

- Components MUST consume raw numerical / ISO data from Zustand Store and apply formatters dynamically:
  - Currency: `formatCurrency(amount)` from `src/lib/formatters.ts` -> `Rp 200.000.000`
  - Carbon Tonnage: `formatCarbon(val)` from `src/lib/formatters.ts` -> `48.200 tCO2e`
  - Land Area: `formatArea(val)` from `src/lib/formatters.ts` -> `2.450 ha`
  - Dates: `formatDate(date)`, `formatDateTime(date)`, `formatLastSeen(date)` from `src/lib/dates.ts`
- Do NOT write custom regex or inline string splits for currency or date formatting inside React components.

---

## 6 — Component Execution Check

Before finishing component development, verify:

- `pnpm frontend:typecheck` passes without errors.
- `pnpm frontend:lint` passes.
- `pnpm frontend:test` (unit + `test:arch`) passes cleanly.
