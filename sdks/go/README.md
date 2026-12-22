# secrets-manager Go SDK

Go client for the native secrets-manager HTTP API.

## Install

```bash
go get github.com/ergurjeetgrewal/secrets-manager/sdks/go/secretsmanager@main-dev
```

Or develop from this folder:

```bash
cd sdks/go
go test ./...
```

## Usage

```go
package main

import (
  "fmt"
  sm "github.com/ergurjeetgrewal/secrets-manager/sdks/go/secretsmanager"
)

func main() {
  c := sm.NewClient("http://127.0.0.1:8000", "YOUR_TOKEN")
  _, _ = c.Secrets.Create("app/db", "s3cret", nil)
  v, _ := c.Secrets.Get("app/db", nil, nil)
  fmt.Println(v)
  _, _ = c.Parameters.Put("/prod/host", "db.internal", "STRING", false)
}
```

## Tests

```bash
go test ./...
```
