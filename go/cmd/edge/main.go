package main

import (
	"encoding/json"
	"flag"
	"log"
	"net/http"
	"os"
	"path/filepath"
	"sync"

	"github.com/helios/experimentation/assign"
)

type experiment struct {
	ExperimentID string           `json:"experiment_id"`
	Salt         string           `json:"salt"`
	Variants     []assign.Variant `json:"variants"`
}

type registry struct {
	mu          sync.RWMutex
	experiments map[string]experiment
}

func loadRegistry(dir string) (*registry, error) {
	entries, err := filepath.Glob(filepath.Join(dir, "*.json"))
	if err != nil {
		return nil, err
	}
	loaded := make(map[string]experiment)
	for _, path := range entries {
		raw, err := os.ReadFile(path)
		if err != nil {
			return nil, err
		}
		var parsed experiment
		if err := json.Unmarshal(raw, &parsed); err != nil {
			return nil, err
		}
		loaded[parsed.ExperimentID] = parsed
	}
	return &registry{experiments: loaded}, nil
}

func (r *registry) handleAssign(w http.ResponseWriter, req *http.Request) {
	experimentID := req.URL.Query().Get("experiment")
	unit := req.URL.Query().Get("unit")
	if experimentID == "" || unit == "" {
		http.Error(w, "experiment and unit are required", http.StatusBadRequest)
		return
	}
	r.mu.RLock()
	definition, ok := r.experiments[experimentID]
	r.mu.RUnlock()
	if !ok {
		http.Error(w, "unknown experiment", http.StatusNotFound)
		return
	}
	variant := assign.Assign(unit, definition.Salt, definition.Variants)
	w.Header().Set("Content-Type", "application/json")
	_ = json.NewEncoder(w).Encode(map[string]string{
		"experiment": experimentID,
		"unit":       unit,
		"variant":    variant,
	})
}

func main() {
	dir := flag.String("config", "../experiments", "directory of experiment config files")
	addr := flag.String("addr", ":8090", "listen address")
	flag.Parse()

	reg, err := loadRegistry(*dir)
	if err != nil {
		log.Fatalf("load registry: %v", err)
	}

	mux := http.NewServeMux()
	mux.HandleFunc("/assign", reg.handleAssign)
	mux.HandleFunc("/healthz", func(w http.ResponseWriter, _ *http.Request) {
		_, _ = w.Write([]byte("ok"))
	})

	log.Printf("edge assignment service listening on %s", *addr)
	log.Fatal(http.ListenAndServe(*addr, mux))
}
