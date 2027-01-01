package client

import (
	"context"
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"testing"
)

func TestParseAgentsResponse(t *testing.T) {
	raw := `{"agents":[{"id":"tot","name":"Tree of Thoughts","description":"test","reference":"Yao","best_for":"puzzles","tradeoffs":"+good","has_visualizer":true,"parameters":{"width":{"type":"int","default":2,"min":1,"max":5,"description":"Branching factor"}}}],"count":1}`

	var resp AgentsResponse
	if err := json.Unmarshal([]byte(raw), &resp); err != nil {
		t.Fatalf("unmarshal error: %v", err)
	}
	if len(resp.Agents) != 1 {
		t.Fatalf("expected 1 agent, got %d", len(resp.Agents))
	}
	a := resp.Agents[0]
	if a.ID != "tot" {
		t.Errorf("expected tot, got %s", a.ID)
	}
	if !a.HasVisualizer {
		t.Error("expected has_visualizer true")
	}
	if a.Parameters["width"].Default != 2 {
		t.Errorf("expected width default 2, got %f", a.Parameters["width"].Default)
	}
}

func TestListModelsLeavesOutStrategyNames(t *testing.T) {
	status, body := 200, `{"data":[{"id":"qwen3.5:4b"},{"id":"qwen3.5:4b+cot"},{"id":"muse-glimmer"},{"id":"muse-glimmer+cot"}]}`
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path != "/v1/models" {
			t.Errorf("asked for %s", r.URL.Path)
		}
		w.WriteHeader(status)
		w.Write([]byte(body))
	}))
	defer srv.Close()

	models, err := NewServerClientAt(srv.URL).ListModels()
	if err != nil || len(models) != 2 || models[0] != "qwen3.5:4b" || models[1] != "muse-glimmer" {
		t.Errorf("got %v, %v", models, err)
	}

	status, body = 502, `{"error":"Could not reach Ollama"}`
	if _, err = NewServerClientAt(srv.URL).ListModels(); err == nil || err.Error() != "Could not reach Ollama" {
		t.Errorf("the gateway's own message is lost: %v", err)
	}
}

func TestParseAgentsResponseEmpty(t *testing.T) {
	raw := `{"agents":[],"count":0}`
	var resp AgentsResponse
	if err := json.Unmarshal([]byte(raw), &resp); err != nil {
		t.Fatalf("unmarshal error: %v", err)
	}
	if len(resp.Agents) != 0 {
		t.Error("expected empty agents")
	}
}

func TestParseStructuredEvent(t *testing.T) {
	raw := `{"event_type":"node","data":{"id":"root","content":"test","score":0.85},"is_update":false}`
	var event StructuredEvent
	if err := json.Unmarshal([]byte(raw), &event); err != nil {
		t.Fatalf("unmarshal error: %v", err)
	}
	if event.EventType != "node" {
		t.Errorf("expected node, got %s", event.EventType)
	}
	if event.IsUpdate {
		t.Error("expected is_update false")
	}
	if event.Data["id"] != "root" {
		t.Errorf("expected root, got %v", event.Data["id"])
	}
}

func TestParseStructuredEventText(t *testing.T) {
	raw := `{"event_type":"text","data":{"content":"hello"},"is_update":false}`
	var event StructuredEvent
	if err := json.Unmarshal([]byte(raw), &event); err != nil {
		t.Fatalf("unmarshal error: %v", err)
	}
	if event.EventType != "text" {
		t.Errorf("expected text, got %s", event.EventType)
	}
	if event.Data["content"] != "hello" {
		t.Errorf("expected hello, got %v", event.Data["content"])
	}
}

func TestParseStructuredEventDone(t *testing.T) {
	raw := `{"event_type":"done","data":{},"is_update":false}`
	var event StructuredEvent
	if err := json.Unmarshal([]byte(raw), &event); err != nil {
		t.Fatalf("unmarshal error: %v", err)
	}
	if event.EventType != "done" {
		t.Errorf("expected done, got %s", event.EventType)
	}
}

func TestGenerateSyncReportsServerError(t *testing.T) {
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		http.Error(w, "boom", http.StatusInternalServerError)
	}))
	defer srv.Close()
	c := &ServerClient{baseURL: srv.URL, client: srv.Client()}

	for i := 0; i < 50; i++ { // the old select race was nondeterministic
		got, err := c.GenerateSync(context.Background(), "m+cot", "q")
		if err == nil {
			t.Fatalf("iteration %d: expected an error, got response %q", i, got)
		}
	}
}

func TestGenerateSyncReturnsStreamedText(t *testing.T) {
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.Write([]byte("{\"response\":\"he\",\"done\":false}\n{\"response\":\"llo\",\"done\":true}\n"))
	}))
	defer srv.Close()
	c := &ServerClient{baseURL: srv.URL, client: srv.Client()}
	got, err := c.GenerateSync(context.Background(), "m", "q")
	if err != nil || got != "hello" {
		t.Fatalf("got %q, %v", got, err)
	}
}

func TestGenerateWithParamsReportsNon200(t *testing.T) {
	srv := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		http.Error(w, "nope", http.StatusBadGateway)
	}))
	defer srv.Close()
	c := &ServerClient{baseURL: srv.URL, client: srv.Client()}
	respCh, errCh := c.GenerateWithParams(context.Background(), "m", "q", nil)
	for range respCh {
	}
	if err := <-errCh; err == nil {
		t.Fatal("expected an error for a 502 response")
	}
}

// The server sends "data" as a bare string for text/query/final events and as
// an object for structured events; both shapes must decode.
func TestParseStructuredEventBareStringData(t *testing.T) {
	raw := `{"event_type":"text","data":"tok ","is_update":false}`
	var event StructuredEvent
	if err := json.Unmarshal([]byte(raw), &event); err != nil {
		t.Fatalf("unmarshal error: %v", err)
	}
	if event.EventType != "text" || event.Data["content"] != "tok " {
		t.Errorf("got type=%q data=%#v", event.EventType, event.Data)
	}

	raw = `{"event_type":"final","data":"the answer","is_update":false}`
	var fin StructuredEvent
	if err := json.Unmarshal([]byte(raw), &fin); err != nil {
		t.Fatalf("unmarshal error: %v", err)
	}
	if fin.Data["content"] != "the answer" {
		t.Errorf("got data=%#v", fin.Data)
	}

	raw = `{"event_type":"done","data":{},"is_update":false}`
	var done StructuredEvent
	if err := json.Unmarshal([]byte(raw), &done); err != nil {
		t.Fatalf("unmarshal error: %v", err)
	}
	if len(done.Data) != 0 {
		t.Errorf("got data=%#v", done.Data)
	}
}
