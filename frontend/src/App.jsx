import { useEffect, useMemo, useState } from 'react'
import './App.css'

const API = 'http://localhost:8001'

function wordCount(text) {
  return text.trim() ? text.trim().split(/\s+/).length : 0
}

function coach(text) {
  const sentences = text.match(/[^.!?]+[.!?]?/g) || []
  const lengths = sentences.map((sentence) => wordCount(sentence))
  const average = lengths.length ? Math.round(lengths.reduce((a, b) => a + b, 0) / lengths.length) : 0
  const variety = lengths.length ? Math.max(...lengths) - Math.min(...lengths) : 0
  const counts = {}
  text.toLowerCase().match(/[a-z']+/g)?.forEach((word) => {
    if (word.length > 4) counts[word] = (counts[word] || 0) + 1
  })
  const repeated = Object.entries(counts).filter(([, count]) => count > 2).length
  return { average, variety, repeated }
}

async function waitForJob(jobId) {
  while (true) {
    const response = await fetch(`${API}/jobs/${jobId}`)
    const job = await response.json()
    if (job.status === 'completed') return job
    if (job.status === 'failed') throw new Error(job.error || 'The job failed')
    await new Promise((resolve) => setTimeout(resolve, 300))
  }
}

function App() {
  const [screen, setScreen] = useState('home')
  const [style, setStyle] = useState('Modern')
  const [text, setText] = useState('')
  const [context, setContext] = useState('')
  const [researchIdea, setResearchIdea] = useState('')
  const [researchKeywords, setResearchKeywords] = useState('')
  const [job, setJob] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [mobileView, setMobileView] = useState('original')
  const [history, setHistory] = useState(() => {
    try {
      return JSON.parse(localStorage.getItem('inkwell-history') || '[]')
    } catch {
      return []
    }
  })

  useEffect(() => {
    localStorage.setItem('inkwell-history', JSON.stringify(history))
  }, [history])

  const scores = useMemo(() => coach(job?.result?.text || text), [job, text])

  async function rewrite() {
    if (!text.trim()) {
      setError('Paste or type something to rewrite.')
      return
    }
    setBusy(true)
    setError('')
    try {
      const response = await fetch(`${API}/rewrite`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text, style, context }),
      })
      if (!response.ok) throw new Error((await response.json()).detail || 'Rewrite failed')
      const { job_id } = await response.json()
      const completed = await waitForJob(job_id)
      setJob(completed)
      setHistory((items) => [
        {
          id: job_id,
          at: new Date().toISOString(),
          style,
          context,
          original: text,
          rewritten: completed.result.text,
        },
        ...items,
      ].slice(0, 20))
      setScreen('workspace')
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  async function startResearch() {
    if (!researchIdea.trim()) {
      setError('Add a research idea to search for sources.')
      return
    }
    setBusy(true)
    setError('')
    try {
      const response = await fetch(`${API}/research`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ idea: researchIdea, keywords: researchKeywords }),
      })
      if (!response.ok) throw new Error((await response.json()).detail || 'Research search failed')
      const { job_id } = await response.json()
      setJob(await waitForJob(job_id))
      setScreen('research-result')
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  async function uploadPdf(file) {
    if (!file) return
    setBusy(true)
    setError('')
    try {
      const form = new FormData()
      form.append('file', file)
      form.append('style', style)
      const response = await fetch(`${API}/pdf`, { method: 'POST', body: form })
      if (!response.ok) throw new Error((await response.json()).detail || 'PDF upload failed')
      const { job_id } = await response.json()
      setJob(await waitForJob(job_id))
      setScreen('workspace')
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  async function exportPdf() {
    if (!job?.id) return
    const response = await fetch(`${API}/jobs/${job.id}/export`, { method: 'POST' })
    if (!response.ok) return
    const blob = await response.blob()
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = 'inkwell-export.pdf'
    link.click()
    URL.revokeObjectURL(url)
  }

  const paragraphs = job?.result?.paragraphs || []

  return (
    <div className="app-shell">
      <div className="orb orb-one" />
      <div className="orb orb-two" />
      <header className="topbar">
        <button className="brand" onClick={() => setScreen('home')} aria-label="Inkwell home">
          <span className="brand-mark">I</span>
          <span>Inkwell</span>
        </button>
        <nav aria-label="Main navigation">
          <button className={screen === 'research' || screen === 'research-result' ? 'active' : ''} onClick={() => setScreen('research')}>Research</button>
          <button className={screen === 'history' ? 'active' : ''} onClick={() => setScreen('history')}>History</button>
        </nav>
      </header>

      {screen === 'home' && (
        <main className="home">
          <div className="intro">
            <p className="eyebrow">Write with your own voice</p>
            <h1>Make it clear.<br />Keep it yours.</h1>
            <p className="lede">Rewrite your draft, understand each change, and keep every fact intact.</p>
            <p className="research-disclaimer">Safe prototype mode: source wording is passed through unchanged until the writing model is connected.</p>
          </div>

          <section className="home-grid" aria-label="Writing tools">
            <div className="upload-arch">
              <label className="upload-button" htmlFor="pdf-upload">
                <span className="upload-symbol">+</span>
                <strong>Upload PDF</strong>
                <span>Up to 10 MB / 30 pages</span>
              </label>
              <input id="pdf-upload" type="file" accept="application/pdf" onChange={(event) => uploadPdf(event.target.files[0])} />
              <p className="format-note">Text PDFs only. Images, tables, columns and custom fonts are not preserved.</p>
            </div>

            <div className="paste-panel">
              <textarea
                value={text}
                onChange={(event) => setText(event.target.value)}
                maxLength={7000}
                aria-label="Text to rewrite"
                placeholder="Paste your draft here..."
              />
              <label className="context-field">
                <span>Keep this context in mind (optional)</span>
                <textarea
                  value={context}
                  onChange={(event) => setContext(event.target.value)}
                  maxLength={2000}
                  aria-label="Context to preserve"
                  placeholder="Audience, purpose, definitions, or constraints..."
                />
              </label>
              <div className="paste-footer">
                <span>{wordCount(text)} / 1000 words</span>
                <div className="style-switch" role="group" aria-label="Writing style">
                  {['Classic', 'Modern'].map((option) => (
                    <button key={option} className={style === option ? 'active' : ''} onClick={() => setStyle(option)}>
                      {option}
                    </button>
                  ))}
                </div>
                <button className="primary" onClick={rewrite} disabled={busy}>
                  {busy ? 'Working...' : 'Rewrite'}
                </button>
              </div>
            </div>
          </section>
          {error && <p className="error" role="alert">{error}</p>}
        </main>
      )}

      {screen === 'research' && (
        <main className="research-page">
          <p className="eyebrow">Researcher · source-first</p>
          <h1>Start with a question.</h1>
          <p className="lede">Search arXiv for relevant papers and get a planning scaffold. No results or claims are invented.</p>
          <section className="research-form">
            <label>
              <span>Your research idea</span>
              <textarea value={researchIdea} onChange={(event) => setResearchIdea(event.target.value)} maxLength={500} placeholder="What would you like to investigate?" />
            </label>
            <label>
              <span>Optional keywords</span>
              <input value={researchKeywords} onChange={(event) => setResearchKeywords(event.target.value)} maxLength={300} placeholder="Add subject terms to refine the search" />
            </label>
            <button className="primary" onClick={startResearch} disabled={busy}>{busy ? 'Searching sources...' : 'Find sources and draft scaffold'}</button>
            {error && <p className="error" role="alert">{error}</p>}
          </section>
          <p className="research-disclaimer">The scaffold is not a completed paper. Verify every source and claim, and add your own methods and results.</p>
        </main>
      )}

      {screen === 'research-result' && job?.type === 'research' && (
        <main className="research-page">
          <p className="eyebrow">Research results</p>
          <h1>Source-backed scaffold</h1>
          <p className="research-disclaimer">{job.result.notice}</p>
          {job.result.draft_sections?.length > 0 ? (
            <div className="research-sections">
              {job.result.draft_sections.map((section) => (
                <article className="research-section" key={section.heading}>
                  <span className="section-status">{section.status}</span>
                  <h2>{section.heading}</h2>
                  <p>{section.content}</p>
                </article>
              ))}
            </div>
          ) : <p className="empty">No draft scaffold is available until relevant sources are found.</p>}

          <section className="source-list">
            <h2>arXiv sources ({job.result.sources.length})</h2>
            {job.result.sources.map((source, index) => (
              <article className="source-item" key={source.id || source.url}>
                <span>[{index + 1}]</span>
                <div>
                  <a href={source.url} target="_blank" rel="noreferrer">{source.title}</a>
                  <p>{source.authors.join(', ')} · {source.published.slice(0, 10)}</p>
                  <p>{source.summary}</p>
                </div>
              </article>
            ))}
          </section>

          <section className="dataset-list">
            <h2>Human-writing dataset candidates</h2>
            <p className="research-disclaimer">These are style-training candidates, not evidence for the research topic. No training was started.</p>
            {job.result.dataset_candidates.map((dataset) => (
              <article className="dataset-item" key={dataset.name}>
                <h3><a href={dataset.url} target="_blank" rel="noreferrer">{dataset.name}</a></h3>
                <p>{dataset.fit}</p>
                <p>{dataset.license_status}</p>
              </article>
            ))}
          </section>
        </main>
      )}

      {screen === 'workspace' && (
        <main className="workspace">
          <div className="workspace-head">
            <div>
              <p className="eyebrow">Review changes</p>
              <h1>Before and after</h1>
            </div>
            <button className="secondary" onClick={exportPdf} disabled={!job}>Export PDF</button>
          </div>

          <div className="mobile-tabs" role="tablist">
            <button className={mobileView === 'original' ? 'active' : ''} onClick={() => setMobileView('original')}>Original</button>
            <button className={mobileView === 'rewritten' ? 'active' : ''} onClick={() => setMobileView('rewritten')}>Rewrite</button>
          </div>

          <div className="workspace-grid">
            <section className={`compare-panel ${mobileView !== 'original' ? 'mobile-hidden' : ''}`} aria-label="Original text">
              <h2>Original</h2>
              {paragraphs.map((paragraph) => (
                <div className="paragraph" key={`o-${paragraph.id}`}>
                  <p>{paragraph.original}</p>
                  <div className="paragraph-actions">
                    <button aria-label="Reject paragraph">Reject</button>
                  </div>
                </div>
              ))}
            </section>

            <section className={`compare-panel ${mobileView !== 'rewritten' ? 'mobile-hidden' : ''}`} aria-label="Rewritten text">
              <h2>Rewrite</h2>
              {paragraphs.map((paragraph) => (
                <div className="paragraph" key={`r-${paragraph.id}`}>
                  <p>{paragraph.rewritten}</p>
                  <div className="paragraph-actions">
                    <button aria-label="Accept paragraph">Accept</button>
                  </div>
                </div>
              ))}
            </section>

            <aside className="coach-rail" aria-label="Writing coach">
              <h2>Coach</h2>
              <div className="score-row">
                <div className="score-circle"><strong>{scores.average}</strong><span>avg. words</span></div>
                <div className="score-circle"><strong>{scores.variety}</strong><span>variety</span></div>
              </div>
              <p><strong>{scores.repeated}</strong> repeated terms</p>
              <p className="tip">Try alternating shorter lines with one longer, more detailed sentence.</p>
            </aside>
          </div>
          {job?.result?.context && (
            <aside className="preserved-context">
              <strong>Context kept with this document</strong>
              <p>{job.result.context}</p>
            </aside>
          )}
        </main>
      )}

      {screen === 'history' && (
        <main className="history-page">
          <p className="eyebrow">Saved on this device</p>
          <h1>History</h1>
          {history.length === 0 ? (
            <p className="empty">No rewrites yet.</p>
          ) : (
            <div className="history-list">
              {history.map((item) => (
                <article className="history-item" key={item.id}>
                  <div>
                    <span className="history-style">{item.style}</span>
                    <h2>{item.rewritten.slice(0, 72)}{item.rewritten.length > 72 ? '...' : ''}</h2>
                    <time>{new Date(item.at).toLocaleString()}</time>
                  </div>
                  <button onClick={() => setHistory((items) => items.filter((entry) => entry.id !== item.id))}>Delete</button>
                </article>
              ))}
            </div>
          )}
        </main>
      )}
    </div>
  )
}

export default App
