# @secrets-manager/sdk

TypeScript/JavaScript client for the native secrets-manager API.

## Install

```bash
npm install @secrets-manager/sdk
# or from this folder:
npm install && npm run build
```

## Usage

```ts
import { Client } from "@secrets-manager/sdk";

const client = new Client({ baseUrl: "http://127.0.0.1:8000", token: "YOUR_TOKEN" });
await client.secrets.create("app/db", "s3cret");
console.log(await client.secrets.get("app/db"));
await client.parameters.put("/prod/host", "db.internal");
```

## Tests

```bash
npm test
```
