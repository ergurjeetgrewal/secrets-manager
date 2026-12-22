package secretsmanager

import (
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"testing"
)

func TestHealthAndSecretGet(t *testing.T) {
	mux := http.NewServeMux()
	mux.HandleFunc("/health", func(w http.ResponseWriter, r *http.Request) {
		_ = json.NewEncoder(w).Encode(map[string]any{
			"status": 200, "message": "OK", "data": map[string]any{"service": "x"},
		})
	})
	mux.HandleFunc("/api/v1/secrets/app/key", func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Query().Get("with_value") != "true" {
			t.Fatalf("missing with_value")
		}
		_ = json.NewEncoder(w).Encode(map[string]any{
			"status": 200, "message": "OK", "data": map[string]any{"secret_string": "val"},
		})
	})
	srv := httptest.NewServer(mux)
	defer srv.Close()

	c := NewClient(srv.URL, "tok")
	h, err := c.Health()
	if err != nil {
		t.Fatal(err)
	}
	if h["service"] != "x" {
		t.Fatalf("got %#v", h)
	}
	v, err := c.Secrets.Get("app/key", nil, nil)
	if err != nil || v != "val" {
		t.Fatalf("get: %v %q", err, v)
	}
}

func TestApiError(t *testing.T) {
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.WriteHeader(401)
		_ = json.NewEncoder(w).Encode(map[string]any{
			"status": 401, "message": "Invalid API token", "data": nil,
		})
	}))
	defer srv.Close()
	c := NewClient(srv.URL, "bad")
	_, err := c.Secrets.List()
	ae, ok := err.(*ApiError)
	if !ok || ae.Status != 401 {
		t.Fatalf("expected ApiError 401, got %#v", err)
	}
}

func TestParameters(t *testing.T) {
	mux := http.NewServeMux()
	mux.HandleFunc("/api/v1/parameters", func(w http.ResponseWriter, r *http.Request) {
		if r.Method == http.MethodPut {
			_ = json.NewEncoder(w).Encode(map[string]any{
				"status": 200, "message": "Parameter saved", "data": map[string]any{"name": "/prod/host"},
			})
			return
		}
		_ = json.NewEncoder(w).Encode(map[string]any{
			"status": 200, "message": "OK", "data": []any{},
		})
	})
	mux.HandleFunc("/api/v1/parameters/prod/host", func(w http.ResponseWriter, r *http.Request) {
		_ = json.NewEncoder(w).Encode(map[string]any{
			"status": 200, "message": "OK", "data": map[string]any{"value": "db.internal"},
		})
	})
	srv := httptest.NewServer(mux)
	defer srv.Close()
	c := NewClient(srv.URL, "tok")
	if _, err := c.Parameters.Put("/prod/host", "db.internal", "STRING", false); err != nil {
		t.Fatal(err)
	}
	v, err := c.Parameters.Get("/prod/host", false)
	if err != nil || v == nil || *v != "db.internal" {
		t.Fatalf("get: %v %#v", err, v)
	}
}
