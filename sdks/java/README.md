# secrets-manager Java SDK

Java 17+ client for the native secrets-manager HTTP API.

## Install

```bash
# from this folder
mvn install
```

Maven coordinates (when published): `com.secretsmanager:secrets-manager-sdk:0.1.0`

## Usage

```java
import com.secretsmanager.sdk.Client;

Client client = new Client("http://127.0.0.1:8000", "YOUR_TOKEN");
client.secrets.create("app/db", "s3cret");
System.out.println(client.secrets.get("app/db"));
client.parameters.put("/prod/host", "db.internal", "STRING", false);
```

## Tests

```bash
mvn test
```
