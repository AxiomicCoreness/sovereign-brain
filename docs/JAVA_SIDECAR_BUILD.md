# Java sidecar build proof (2026-12-23)

**Package:** `com.fruitfly.brain`  
**Artifact id (pom):** `sovereign-brain` `1.0.0-SOVEREIGN`

## Local result (javac --release 17 + slf4j 2.0.16)

```
Sovereign Brain starting. phi = 1.618033988749895
Connectome built: 144 neurons, 1007 synapses
Dark-state verify: true lambda2=1.0 residual=0.0
Quadratic-seed residual: 0.0
... phases ... -> DARK_STATE
Simulation complete ... final state = DARK_STATE
Sovereign Brain terminated
```

## Note

`pom.xml` expects Maven + SLF4J; plain `javac` needs `-cp` to `slf4j-api` (and runtime simple binding). Encoding must be UTF-8 (≤ in SovereignAutomaton comment).
