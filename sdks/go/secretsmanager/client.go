package secretsmanager

import (
	"bytes"
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"net/url"
	"strings"
	"time"
)

// Envelope is the Prosbro-style API response shape.
type Envelope struct {
	Status  int             `json:"status"`
	Message string          `json:"message"`
	Data    json.RawMessage `json:"data"`
}

// ApiError is returned when status >= 400.
type ApiError struct {
	Status  int
	Message string
	Data    json.RawMessage
}

func (e *ApiError) Error() string {
	return fmt.Sprintf("%d: %s", e.Status, e.Message)
}

// Client talks to the native secrets-manager HTTP API.
type Client struct {
	BaseURL    string
	Token      string
	HTTPClient *http.Client

	Secrets    *SecretsAPI
	Parameters *ParametersAPI
	Firms      *FirmsAPI
}

func NewClient(baseURL, token string) *Client {
	c := &Client{
		BaseURL: strings.TrimRight(baseURL, "/"),
		Token:   token,
		HTTPClient: &http.Client{
			Timeout: 30 * time.Second,
		},
	}
	c.Secrets = &SecretsAPI{c: c}
	c.Parameters = &ParametersAPI{c: c}
	c.Firms = &FirmsAPI{c: c}
	return c
}

func (c *Client) request(method, path string, body any, out any) error {
	var reader io.Reader
	if body != nil {
		b, err := json.Marshal(body)
		if err != nil {
			return err
		}
		reader = bytes.NewReader(b)
	}
	req, err := http.NewRequest(method, c.BaseURL+path, reader)
	if err != nil {
		return err
	}
	req.Header.Set("Authorization", "Bearer "+c.Token)
	req.Header.Set("Accept", "application/json")
	if body != nil {
		req.Header.Set("Content-Type", "application/json")
	}
	resp, err := c.HTTPClient.Do(req)
	if err != nil {
		return err
	}
	defer resp.Body.Close()
	raw, err := io.ReadAll(resp.Body)
	if err != nil {
		return err
	}
	var env Envelope
	if err := json.Unmarshal(raw, &env); err != nil {
		return &ApiError{Status: resp.StatusCode, Message: string(raw)}
	}
	if env.Status == 0 && resp.StatusCode != 0 {
		return &ApiError{Status: resp.StatusCode, Message: "Response missing Prosbro envelope", Data: raw}
	}
	if env.Status >= 400 || resp.StatusCode >= 400 {
		return &ApiError{Status: env.Status, Message: env.Message, Data: env.Data}
	}
	if out == nil || len(env.Data) == 0 || string(env.Data) == "null" {
		return nil
	}
	return json.Unmarshal(env.Data, out)
}

func (c *Client) Health() (map[string]any, error) {
	var out map[string]any
	return out, c.request(http.MethodGet, "/health", nil, &out)
}

type FirmsAPI struct{ c *Client }

func (f *FirmsAPI) Me() (map[string]any, error) {
	var out map[string]any
	return out, f.c.request(http.MethodGet, "/api/v1/firms/me", nil, &out)
}

type SecretsAPI struct{ c *Client }

func (s *SecretsAPI) Create(name, secretString string, description *string) (map[string]any, error) {
	payload := map[string]any{"name": name, "secret_string": secretString, "description": description}
	var out map[string]any
	return out, s.c.request(http.MethodPost, "/api/v1/secrets", payload, &out)
}

func (s *SecretsAPI) Describe(name string) (map[string]any, error) {
	var out map[string]any
	return out, s.c.request(http.MethodGet, "/api/v1/secrets/"+name, nil, &out)
}

func (s *SecretsAPI) Get(name string, stage *string, version *int) (string, error) {
	q := url.Values{"with_value": {"true"}}
	if stage != nil {
		q.Set("stage", *stage)
	}
	if version != nil {
		q.Set("version", fmt.Sprintf("%d", *version))
	}
	var out map[string]any
	if err := s.c.request(http.MethodGet, "/api/v1/secrets/"+name+"?"+q.Encode(), nil, &out); err != nil {
		return "", err
	}
	v, _ := out["secret_string"].(string)
	return v, nil
}

func (s *SecretsAPI) Put(name, secretString string, promoteToCurrent bool) (map[string]any, error) {
	payload := map[string]any{"secret_string": secretString, "promote_to_current": promoteToCurrent}
	var out map[string]any
	return out, s.c.request(http.MethodPut, "/api/v1/secrets/"+name, payload, &out)
}

func (s *SecretsAPI) List() ([]map[string]any, error) {
	var out []map[string]any
	return out, s.c.request(http.MethodGet, "/api/v1/secrets", nil, &out)
}

func (s *SecretsAPI) Delete(name string) error {
	return s.c.request(http.MethodDelete, "/api/v1/secrets/"+name, nil, nil)
}

type ParametersAPI struct{ c *Client }

func paramPath(name string) string {
	if strings.HasPrefix(name, "/") {
		return name
	}
	return "/" + name
}

func (p *ParametersAPI) Put(name, value, typ string, overwrite bool) (map[string]any, error) {
	if typ == "" {
		typ = "STRING"
	}
	payload := map[string]any{
		"name": paramPath(name), "value": value, "type": typ, "overwrite": overwrite,
	}
	var out map[string]any
	return out, p.c.request(http.MethodPut, "/api/v1/parameters", payload, &out)
}

func (p *ParametersAPI) Get(name string, decrypt bool) (*string, error) {
	q := url.Values{"with_decryption": {fmt.Sprintf("%t", decrypt)}}
	var out map[string]any
	if err := p.c.request(http.MethodGet, "/api/v1/parameters"+paramPath(name)+"?"+q.Encode(), nil, &out); err != nil {
		return nil, err
	}
	if out["value"] == nil {
		return nil, nil
	}
	v, _ := out["value"].(string)
	return &v, nil
}

func (p *ParametersAPI) List(path string, recursive bool) ([]map[string]any, error) {
	q := url.Values{"recursive": {fmt.Sprintf("%t", recursive)}}
	if path != "" {
		q.Set("path", path)
	}
	var out []map[string]any
	return out, p.c.request(http.MethodGet, "/api/v1/parameters?"+q.Encode(), nil, &out)
}

func (p *ParametersAPI) Delete(name string) error {
	return p.c.request(http.MethodDelete, "/api/v1/parameters"+paramPath(name), nil, nil)
}
