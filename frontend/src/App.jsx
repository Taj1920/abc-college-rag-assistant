import { useCallback, useEffect, useRef, useState } from "react";
import { checkHealth, sendChatMessage, uploadDocument } from "./services/api";
import "./App.css";

const suggestions = [
  { icon: "◈", title: "Admissions", prompt: "What is the admission process at ABC College?" },
  { icon: "▤", title: "Academics", prompt: "What academic programmes are available?" },
  { icon: "₹", title: "Fees", prompt: "Where can I find information about college fees?" },
  { icon: "⌂", title: "Campus life", prompt: "What facilities are available on campus?" },
];

function Icon({ name, size = 18 }) {
  const paths = {
    chat: <><path d="M21 11.5a8.5 8.5 0 0 1-9 8.5 9 9 0 0 1-4-.9L3 21l1.9-4.7A8.5 8.5 0 1 1 21 11.5Z" /><path d="M8 11h8M8 15h5" /></>,
    upload: <><path d="M12 16V4m-4 4 4-4 4 4" /><path d="M20 16.5v3a1.5 1.5 0 0 1-1.5 1.5h-13A1.5 1.5 0 0 1 4 19.5v-3" /></>,
    book: <><path d="M4 5.5A2.5 2.5 0 0 1 6.5 3H20v16H6.5A2.5 2.5 0 0 0 4 21Z" /><path d="M4 5.5v13A2.5 2.5 0 0 1 6.5 16H20" /></>,
    arrow: <><path d="M7 17 17 7M7 7h10v10" /></>,
    send: <><path d="m22 2-7 20-4-9-9-4Z" /><path d="M22 2 11 13" /></>,
    shield: <><path d="M12 22s8-4 8-11V5l-8-3-8 3v6c0 7 8 11 8 11Z" /><path d="m9 12 2 2 4-4" /></>,
    file: <><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8Z" /><path d="M14 2v6h6M8 13h8M8 17h8" /></>,
    check: <path d="m5 12 4 4L19 6" />,
    alert: <><path d="M10.3 3.9 2.4 18a2 2 0 0 0 1.7 3h15.8a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0Z" /><path d="M12 9v4m0 4h.01" /></>,
    external: <><path d="M14 3h7v7m0-7L10 14" /><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6" /></>,
    info: <><circle cx="12" cy="12" r="10" /><path d="M12 16v-4m0-4h.01" /></>,
  };
  return <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{paths[name] || paths.file}</svg>;
}

function Brand({ compact = false }) {
  return <div className={`brand ${compact ? "brand-compact" : ""}`}>
    <div className="brand-mark"><span>S</span></div>
    {!compact && <div className="brand-copy"><strong>SmartCampus</strong><span>ABC COLLEGE</span></div>}
  </div>;
}

function Sidebar({ page, setPage, health }) {
  return <aside className="sidebar">
    <Brand />
    <div className="workspace-label">WORKSPACE</div>
    <nav className="side-nav" aria-label="Main navigation">
      <button className={page === "chat" ? "nav-item active" : "nav-item"} onClick={() => setPage("chat")}><Icon name="chat" /><span>Student assistant</span><kbd>⌘ 1</kbd></button>
      <button className={page === "upload" ? "nav-item active" : "nav-item"} onClick={() => setPage("upload")}><Icon name="upload" /><span>Knowledge upload</span><kbd>⌘ 2</kbd></button>
    </nav>
    <div className="sidebar-bottom">
      <div className="help-card"><div className="help-icon"><Icon name="book" /></div><strong>Need a hand?</strong><p>Ask the assistant about college information and resources.</p><button onClick={() => setPage("chat")}>Start a conversation <Icon name="arrow" size={14} /></button></div>
      <div className="api-status"><span className={health === "online" ? "status-dot online" : "status-dot"} /><span>API {health === "online" ? "connected" : health === "checking" ? "checking…" : "unavailable"}</span></div>
      <div className="profile"><div className="avatar">A</div><div><strong>ABC College</strong><span>Campus workspace</span></div><span className="profile-more">···</span></div>
    </div>
  </aside>;
}

function Topbar({ page, health, onRefresh }) {
  return <header className="topbar">
    <div className="breadcrumb"><span>Workspace</span><b>/</b><strong>{page === "chat" ? "Student assistant" : "Knowledge upload"}</strong></div>
    <div className="topbar-right"><div className="topbar-status"><span className={health === "online" ? "status-dot online" : "status-dot"} />{health === "online" ? "All systems operational" : "API connection"}</div><button className="icon-button" title="Refresh API status" onClick={onRefresh}>↻</button><div className="top-avatar">A</div></div>
  </header>;
}

function Welcome({ onSuggestion }) {
  return <div className="welcome">
    <div className="welcome-eyebrow"><span className="sparkle">✳</span> YOUR CAMPUS, ONE CONVERSATION AWAY</div>
    <h1>How can I help you<br /><span>today?</span></h1>
    <p className="welcome-description">Your intelligent guide to ABC College. Ask questions about admissions, academics, campus facilities, and more.</p>
    <div className="suggestion-grid">{suggestions.map((item) => <button className="suggestion-card" key={item.title} onClick={() => onSuggestion(item.prompt)}><span className="suggestion-icon">{item.icon}</span><span><strong>{item.title}</strong><small>{item.prompt}</small></span><Icon name="arrow" size={15} /></button>)}</div>
  </div>;
}

function Sources({ sources }) {
  if (!sources?.length) return null;
  return <div className="sources"><div className="sources-heading"><Icon name="book" size={14} /> SOURCES <span>{sources.length}</span></div><div className="source-list">{sources.map((source, index) => <div className="source-item" key={`${source.source}-${index}`}><span className="source-number">{index + 1}</span><span className="source-name" title={source.source}>{source.source?.split("/").pop() || "College document"}</span><span className="source-score">{Number(source.score).toFixed(3)}</span></div>)}</div><p className="source-note">Answers are grounded in the college documents retrieved for your question.</p></div>;
}

function ChatPage({ health }) {
  const [messages, setMessages] = useState([]);
  const [question, setQuestion] = useState("");
  const [sending, setSending] = useState(false);
  const scrollRef = useRef(null);
  const inputRef = useRef(null);

  useEffect(() => { scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" }); }, [messages, sending]);

  const submit = useCallback(async (value = question) => {
    const text = value.trim();
    if (!text || sending) return;
    setQuestion("");
    setMessages((current) => [...current, { role: "user", content: text }]);
    setSending(true);
    try {
      const result = await sendChatMessage(text);
      setMessages((current) => [...current, { role: "assistant", content: result.answer, sources: result.sources || [] }]);
    } catch (err) {
      setMessages((current) => [...current, { role: "error", content: err.message }]);
    } finally {
      setSending(false);
      inputRef.current?.focus();
    }
  }, [question, sending]);

  return <section className="chat-layout">
    <div className="chat-heading"><div><div className="eyebrow">STUDENT SERVICES</div><h2>Student assistant</h2><p>Ask anything about ABC College. I'm here to help.</p></div><div className="secure-label"><Icon name="shield" size={15} /> Document-grounded answers</div></div>
    <div className="chat-panel">
      <div className="conversation" ref={scrollRef}>
        {messages.length === 0 ? <Welcome onSuggestion={(value) => submit(value)} /> : <div className="message-list">
          <div className="conversation-date">TODAY · CONVERSATION</div>
          {messages.map((message, index) => <article className={`message-row ${message.role}`} key={index}>
            <div className={message.role === "user" ? "message-avatar user-avatar" : "message-avatar assistant-avatar"}>{message.role === "user" ? "Y" : <Brand compact />}</div>
            <div className="message-content"><div className="message-author">{message.role === "user" ? "You" : message.role === "error" ? "Request issue" : "SmartCampus Assistant"}</div><div className={message.role === "error" ? "message-bubble error-bubble" : "message-bubble"}>{message.content}</div>{message.role === "assistant" && <Sources sources={message.sources} />}</div>
          </article>)}
          {sending && <article className="message-row assistant"><div className="message-avatar assistant-avatar"><Brand compact /></div><div className="message-content"><div className="message-author">SmartCampus Assistant</div><div className="message-bubble typing"><span /><span /><span /> <small>Searching college knowledge…</small></div></div></article>}
        </div>}
      </div>
      <div className="composer-wrap">
        <form className="composer" onSubmit={(event) => { event.preventDefault(); submit(); }}>
          <textarea ref={inputRef} rows="1" value={question} onChange={(event) => setQuestion(event.target.value)} onKeyDown={(event) => { if (event.key === "Enter" && !event.shiftKey) { event.preventDefault(); submit(); } }} placeholder="Ask a question about ABC College…" aria-label="Your question" disabled={sending} />
          <button className="send-button" type="submit" disabled={!question.trim() || sending} aria-label="Send message"><Icon name="send" size={17} /></button>
        </form>
        <div className="composer-foot"><span><Icon name="shield" size={12} /> Responses are generated from college documents</span><span>ENTER TO SEND · SHIFT + ENTER FOR NEW LINE</span></div>
      </div>
    </div>
    <div className="chat-footnote"><span className={health === "online" ? "status-dot online" : "status-dot"} />{health === "online" ? "Connected to SmartCampus API" : "Backend connection is not available"}<span className="footnote-separator">·</span>AI can make mistakes. Verify important information with the college.</div>
  </section>;
}

function UploadPage() {
  const [file, setFile] = useState(null);
  const [dragging, setDragging] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const fileRef = useRef(null);

  const chooseFile = (candidate) => {
    if (!candidate) return;
    setResult(null); setError(""); setFile(candidate);
  };
  const submit = async (event) => {
    event.preventDefault();
    if (!file || uploading) return;
    setUploading(true); setError(""); setResult(null);
    try {
      const response = await uploadDocument(file);
      setResult(response); setFile(null);
      if (fileRef.current) fileRef.current.value = "";
    } catch (err) { setError(err.message); }
    finally { setUploading(false); }
  };

  return <section className="upload-page">
    <div className="page-heading"><div><div className="eyebrow">ADMINISTRATION</div><h2>Knowledge upload</h2><p>Add college documents to the assistant's knowledge base.</p></div><div className="admin-tag"><Icon name="shield" size={14} /> ADMIN WORKSPACE</div></div>
    <div className="upload-columns">
      <form className="upload-card" onSubmit={submit}>
        <div className="card-heading"><div className="card-icon"><Icon name="upload" size={19} /></div><div><h3>Upload a document</h3><p>Select a file to add it to the knowledge base.</p></div></div>
        <input ref={fileRef} className="visually-hidden" type="file" onChange={(event) => chooseFile(event.target.files?.[0])} />
        <div className={dragging ? "dropzone dragging" : "dropzone"} onDragOver={(event) => { event.preventDefault(); setDragging(true); }} onDragLeave={() => setDragging(false)} onDrop={(event) => { event.preventDefault(); setDragging(false); chooseFile(event.dataTransfer.files?.[0]); }}>
          <div className="drop-icon"><Icon name="file" size={25} /></div><strong>Drag and drop your file here</strong><span>or</span><button type="button" className="browse-button" onClick={() => fileRef.current?.click()}>Browse files</button><small>Supported formats are validated by the server · One file per upload</small>
        </div>
        {file && <div className="selected-file"><div className="selected-file-icon"><Icon name="file" /></div><div className="selected-file-info"><strong>{file.name}</strong><span>{(file.size / 1024 / 1024).toFixed(2)} MB</span></div><button type="button" className="remove-file" onClick={() => { setFile(null); if (fileRef.current) fileRef.current.value = ""; }} aria-label="Remove selected file">×</button></div>}
        {error && <div className="feedback error-feedback"><Icon name="alert" size={16} />{error}</div>}
        {result && <div className="feedback success-feedback"><Icon name="check" size={16} /><div><strong>Upload accepted</strong><span>{result.message || "Ingestion has been scheduled."}</span><small>Document ID: {result.document_id}</small></div></div>}
        <button className="primary-button upload-submit" type="submit" disabled={!file || uploading}>{uploading ? <><span className="button-spinner" /> Uploading…</> : <><Icon name="upload" size={16} /> Upload document</>}</button>
        <p className="upload-disclaimer">Uploading starts background ingestion. The API currently returns a pending status; this screen does not track processing progress.</p>
      </form>
      <aside className="process-card">
        <div className="process-card-top"><span className="eyebrow">HOW IT WORKS</span><span className="process-badge">AUTOMATED</span></div><h3>From document<br />to knowledge.</h3><p>Your upload moves through the SmartCampus ingestion pipeline before it can be used to answer student questions.</p>
        <div className="process-steps">
          <div className="process-step"><span className="step-number">01</span><div><strong>Secure upload</strong><small>File validation and duplicate detection</small></div><Icon name="check" size={16} /></div>
          <div className="process-step"><span className="step-number">02</span><div><strong>Document processing</strong><small>Docling extraction and text cleaning</small></div><Icon name="check" size={16} /></div>
          <div className="process-step"><span className="step-number">03</span><div><strong>Knowledge indexing</strong><small>Chunking, embeddings and Pinecone</small></div><Icon name="check" size={16} /></div>
          <div className="process-step"><span className="step-number">04</span><div><strong>Ready for retrieval</strong><small>Relevant content can support answers</small></div><span className="step-pending">BACKGROUND</span></div>
        </div>
        <div className="process-note"><Icon name="info" size={16} /> Upload one document at a time. Duplicate files are rejected by the API.</div>
      </aside>
    </div>
  </section>;
}

function App() {
  const [page, setPage] = useState("chat");
  const [health, setHealth] = useState("checking");
  const refreshHealth = useCallback(async () => {
    setHealth("checking");
    try { await checkHealth(); setHealth("online"); }
    catch { setHealth("offline"); }
  }, []);
  useEffect(() => { refreshHealth(); }, [refreshHealth]);

  return <div className="app-shell">
    <Sidebar page={page} setPage={setPage} health={health} />
    <main className="main-area"><Topbar page={page} health={health} onRefresh={refreshHealth} /><div className="main-content">{page === "chat" ? <ChatPage health={health} /> : <UploadPage />}</div><footer className="app-footer"><span>© 2026 SmartCampus Assistant</span><span>POWERED BY RETRIEVAL-AUGMENTED GENERATION</span><a href="https://github.com/Taj1920/abc-college-rag-assistant" target="_blank" rel="noreferrer">Project repository <Icon name="external" size={12} /></a></footer></main>
  </div>;
}

export default App;
