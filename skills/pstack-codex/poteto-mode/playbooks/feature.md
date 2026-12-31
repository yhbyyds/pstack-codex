### Feature
1. Trace callers and write the observable acceptance contract. Read **architect**, name the data shape and owner. Prefer typed variants or a registry to scattered flags.
2. Check four dimensions: blocking prerequisites, independent streams, shared mutable state, smallest safe decomposition. Re-evaluate at boundaries. Split shared writes first, otherwise sequence. A coupled behavior gets one writer.
3. Where real alternatives matter use **arena**; name inputs, boundary and success criteria. Build the smallest vertical slice including failure states and integrate each caller. Test behavior rather than internal arrangement.
4. Verify on the actual surface, negative path, interaction and performance if relevant. Inconclusive is a gap. Contest a risky diff via **interrogate**, then recheck the revised artifact. Stage the explanation in verifiable units. Read opening-a-pr.md only if requested.
5. Return decisions, implementation, commands, results and remaining trade-offs.
