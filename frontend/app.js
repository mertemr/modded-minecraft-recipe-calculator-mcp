(() => {
  const { createElement: h, useState, useEffect } = React;

  // TODO(roadmap-frontend):
  // - Item search/autocomplete using loaded namespaces.
  // - Better error display and retry; validation for item_id.
  // - Diagram UX: expand/collapse, tooltips, export as SVG/PNG.
  // - Persist last used instance_path in localStorage.
  // - Optionally integrate with async endpoints for long runs.

  function App() {
    const [itemId, setItemId] = useState("minecraft:stick");
    const [qty, setQty] = useState(1);
    const [apiBase, setApiBase] = useState("http://localhost:8000");
    const [instancePath, setInstancePath] = useState("/data/instance");
    const [diagram, setDiagram] = useState(true);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState("");
    const [result, setResult] = useState(null);
    const [instances, setInstances] = useState([]);
    const [instancesLoading, setInstancesLoading] = useState(false);
    const [instancesError, setInstancesError] = useState("");

    useEffect(() => {
      if (result && result.mermaid) {
        try {
          mermaid.initialize({ startOnLoad: false, theme: 'dark' });
          const target = document.getElementById('diagram');
          if (target) {
            mermaid.render('theGraph', result.mermaid).then(({ svg }) => {
              target.innerHTML = svg;
            }).catch(() => {
              target.innerHTML = "<em class='bad'>Mermaid render failed</em>";
            });
          }
        } catch (e) {
          console.error(e);
        }
      }
    }, [result]);

    async function onCalculate() {
      setLoading(true);
      setError("");
      setResult(null);
      try {
        const base = apiBase.replace(/\/$/, "");
        const res = await fetch(`${base}/calculate`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ item_id: itemId, quantity: Number(qty), instance_path: instancePath, diagram }),
        });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = await res.json();
        setResult(data);
      } catch (e) {
        setError(e.message || String(e));
      } finally {
        setLoading(false);
      }
    }

    async function onDiscoverInstances() {
      setInstancesLoading(true);
      setInstancesError("");
      setInstances([]);
      try {
        const base = apiBase.replace(/\/$/, "");
        const res = await fetch(`${base}/instances`);
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = await res.json();
        setInstances(data.instances || []);
      } catch (e) {
        setInstancesError(e.message || String(e));
      } finally {
        setInstancesLoading(false);
      }
    }

    function onSelectInstance(instance) {
      setInstancePath(instance.path);
    }

    return h('div', { className: 'grid' }, [
      h('div', {}, [
        h('label', {}, 'API Base URL (e.g., http://localhost:8000)'),
        h('input', { type: 'text', value: apiBase, onChange: e => setApiBase(e.target.value) }),
      ]),
      h('div', {}, [
        h('label', {}, 'Item ID (e.g., minecraft:stick)'),
        h('input', { type: 'text', value: itemId, onChange: e => setItemId(e.target.value) }),
      ]),
      h('div', { className: 'row' }, [
        h('div', {}, [
          h('label', {}, 'Quantity'),
          h('input', { type: 'number', min: 1, value: qty, onChange: e => setQty(e.target.value) }),
        ]),
        h('div', {}, [
          h('label', {}, 'Mermaid'),
          h('div', { className: 'checkbox' }, [
            h('input', { id: 'cb', type: 'checkbox', checked: diagram, onChange: e => setDiagram(e.target.checked) }),
            h('label', { htmlFor: 'cb' }, 'Diagram')
          ])
        ]),
        h('div', {}, [
          h('label', {}, '\u00A0'),
          h('button', { onClick: onCalculate, disabled: loading }, loading ? 'Working...' : 'Calculate'),
        ]),
      ]),
      h('div', {}, [
        h('label', {}, 'Instance path inside container'),
        h('div', { className: 'row' }, [
          h('div', {}, [
            h('input', { type: 'text', value: instancePath, onChange: e => setInstancePath(e.target.value) }),
          ]),
          h('div', {}, [
            h('button', { onClick: onDiscoverInstances, disabled: instancesLoading }, instancesLoading ? 'Discovering...' : 'Discover Instances'),
          ]),
        ]),
        h('div', { className: 'muted' }, 'Default /data/instance. Map your local instance "minecraft" folder to /data/instance using docker-compose.'),
      ]),
      instancesError ? h('div', { className: 'bad' }, `Instance Discovery Error: ${instancesError}`) : null,
      instances.length > 0 ? h('div', {}, [
        h('label', {}, 'Discovered Instances'),
        h('div', { style: { maxHeight: '200px', overflowY: 'auto', border: '1px solid #2a3a64', borderRadius: '8px', padding: '8px', background: '#0f152b' } }, 
          instances.map((instance, i) => 
            h('div', { 
              key: i, 
              className: 'instance-item',
              style: { 
                padding: '8px', 
                marginBottom: '4px', 
                cursor: 'pointer', 
                borderRadius: '4px',
                border: instancePath === instance.path ? '2px solid #2a6df5' : '1px solid #1f2a4a',
                background: instancePath === instance.path ? '#1a2444' : '#12192f'
              },
              onClick: () => onSelectInstance(instance)
            }, [
              h('div', { style: { fontWeight: 'bold', color: '#e8ecf1' } }, instance.name),
              h('div', { style: { fontSize: '12px', color: '#9ca3af' } }, `${instance.launcher} | ${instance.version || 'Unknown version'} | ${instance.mods_count} mods`),
              h('div', { style: { fontSize: '11px', color: '#6b7280', wordBreak: 'break-all' } }, instance.path),
            ])
          )
        )
      ]) : null,
      error ? h('div', { className: 'bad' }, `Error: ${error}`) : null,
      result ? h('div', {}, [
        h('h2', {}, 'Analysis'),
        h('pre', {}, JSON.stringify(result.analysis || result, null, 2)),
        (result.mermaid && diagram) ? h('div', {}, [
          h('h2', {}, 'Diagram'),
          h('div', { id: 'diagram' })
        ]) : null,
      ]) : null,
    ]);
  }

  ReactDOM.createRoot(document.getElementById('root')).render(h(App));
})();
