import { useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { ShieldCheck, ShieldAlert, Cpu, Layers, DollarSign, ArrowRight, Loader2, Link2, Mic } from "lucide-react";
import { Link } from "react-router-dom";

export function UserDashboard({ session, auth }) {
  const [goal, setGoal] = useState("");
  const [isListening, setIsListening] = useState(false);

  const handleStart = (e) => {
    e.preventDefault();
    if (!goal.trim()) return;
    session.sendGoal(goal, []);
  };

  const startListening = () => {
    const SpeechRecognition = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    if (!SpeechRecognition) {
      alert("Speech recognition is not supported in this browser.");
      return;
    }
    const recognition = new SpeechRecognition();
    recognition.onstart = () => setIsListening(true);
    recognition.onresult = (event: any) => {
      const transcript = event.results[0][0].transcript;
      setGoal(transcript);
      // Optional: automatically start the audit
      // session.sendGoal(transcript, []);
    };
    recognition.onend = () => setIsListening(false);
    recognition.start();
  };

  // Helper to parse the report into sections based on our deterministic format
  const parseReport = (reportText) => {
    if (!reportText) return null;
    const sections = {
      executive: "",
      reconciliation: "",
      logic: "",
      optimization: ""
    };

    const lines = reportText.split("\n");
    let currentSection = "";

    for (const line of lines) {
      if (line.match(/Executive Summary:/i)) { 
        currentSection = "executive"; 
        sections.executive = line.replace(/^.*?Executive Summary:\s*\**\s*/i, "").trim(); 
      }
      else if (line.match(/Reconciliation Breakdown:/i)) { 
        currentSection = "reconciliation"; 
        sections.reconciliation = line.replace(/^.*?Reconciliation Breakdown:\s*\**\s*/i, "").trim() + "\n"; 
      }
      else if (line.match(/Licensing Logic Applied:/i)) { 
        currentSection = "logic"; 
        sections.logic = line.replace(/^.*?Licensing Logic Applied:\s*\**\s*/i, "").trim(); 
      }
      else if (line.match(/Optimization Recommendations:/i)) { 
        currentSection = "optimization"; 
        sections.optimization = line.replace(/^.*?Optimization Recommendations:\s*\**\s*/i, "").trim(); 
      }
      else if (currentSection && line.trim() !== "") {
        sections[currentSection] += "\n" + line;
      }
    }
    return sections;
  };

  const parsed = parseReport(session.report);
  const isCompliant = parsed?.executive?.toLowerCase().includes("not compliant") === false;

  return (
    <div className="h-full w-full overflow-y-auto bg-[#0a0f1c] text-slate-200 font-sans selection:bg-indigo-500/30">
      
      {/* Navbar */}
      <nav className="border-b border-white/10 bg-black/40 backdrop-blur-md px-6 py-4 flex justify-between items-center sticky top-0 z-50">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-indigo-500 to-purple-600 flex items-center justify-center shadow-lg shadow-indigo-500/20">
            <ShieldCheck className="w-6 h-6 text-white" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-white tracking-tight">Licensing Assistant</h1>
            <p className="text-[10px] text-indigo-300/80 font-bold tracking-widest uppercase">Enterprise Suite</p>
          </div>
        </div>
        
        <div className="flex items-center gap-6">
          <Link to="/admin" className="text-sm font-medium text-slate-300 hover:text-white transition-colors flex items-center gap-2 bg-white/5 hover:bg-white/10 px-4 py-2 rounded-full border border-white/10">
            <Cpu className="w-4 h-4" />
            Developer Workbench
          </Link>
          <div className="flex items-center gap-3 pl-6 border-l border-white/10">
            <div className="w-8 h-8 rounded-full bg-indigo-500/20 flex items-center justify-center border border-indigo-500/30 text-indigo-300 text-sm font-bold">
              {auth.user?.username?.charAt(0).toUpperCase() || "U"}
            </div>
          </div>
        </div>
      </nav>

      {/* Centered Main Area */}
      <div className="w-full flex flex-col items-center justify-center min-h-[calc(100vh-80px)] px-6 pb-20">
        <main className="w-full max-w-4xl flex flex-col items-center justify-center">
          
          {/* Header Section */}
          <div className="w-full text-center mb-12 flex flex-col items-center">
            <h2 className="text-4xl md:text-5xl font-extrabold tracking-tight text-white mb-4 text-center">
              Automated License Reconciliation
            </h2>
            <p className="text-lg text-slate-400 max-w-2xl text-center mx-auto">
              Instantly audit your CMDB inventory against publisher rulebooks using deterministic logic. Ensure compliance and optimize costs globally.
            </p>
          </div>

          {/* Input Card */}
          {(!session.isRunning && !session.report) && (
            <div className="w-full max-w-3xl relative group">
              <div className="absolute -inset-1 bg-gradient-to-r from-indigo-500 to-purple-600 rounded-2xl blur opacity-20 group-hover:opacity-30 transition duration-500"></div>
              <form onSubmit={handleStart} className="relative bg-[#111827] ring-1 ring-white/10 rounded-2xl p-2 flex items-center shadow-2xl">
                <div className="pl-6 text-indigo-400"><Layers className="w-6 h-6" /></div>
                <input 
                  type="text" 
                  value={goal}
                  onChange={(e) => setGoal(e.target.value)}
                  placeholder="e.g., Audit Microsoft SQL Server installations in Production"
                  className="w-full bg-transparent border-none outline-none text-lg text-white px-6 py-4 placeholder-slate-500 text-center"
                />
                <button 
                  type="button" 
                  onClick={startListening}
                  className={`p-4 rounded-xl font-semibold transition-all flex items-center justify-center flex-shrink-0 ml-2 mr-2 ${isListening ? 'bg-rose-500/20 text-rose-500 animate-pulse' : 'bg-white/5 hover:bg-white/10 text-slate-400'}`}
                  title="Speak Audit Query"
                >
                  <Mic className="w-5 h-5" />
                </button>
                <button 
                  type="submit" 
                  disabled={!goal.trim()}
                  className="bg-indigo-600 hover:bg-indigo-500 text-white px-8 py-4 rounded-xl font-semibold transition-all flex items-center justify-center gap-2 disabled:opacity-50 disabled:cursor-not-allowed flex-shrink-0"
                >
                  Run Audit
                  <ArrowRight className="w-5 h-5" />
                </button>
              </form>
            </div>
          )}


          {/* Loading State */}
          {session.isRunning && (
            <div className="w-full max-w-2xl bg-[#111827] border border-white/10 rounded-3xl p-12 flex flex-col items-center justify-center text-center shadow-2xl">
              <Loader2 className="w-16 h-16 text-indigo-500 animate-spin block mb-6" />
              <h3 className="text-2xl font-bold text-white mb-3">Analyzing CMDB & Entitlements...</h3>
              <p className="text-slate-400">Our deterministic agent is executing publisher specific calculations in the secure sandbox.</p>
              <div className="mt-8 flex justify-center w-full">
                <div className="h-1.5 w-32 bg-white/10 rounded-full overflow-hidden flex justify-start">
                  <div className="h-full bg-indigo-500 w-1/2 animate-pulse rounded-full"></div>
                </div>
              </div>
            </div>
          )}

          {/* Results Dashboard */}
          {!session.isRunning && parsed && (
            <div className="w-full max-w-5xl space-y-8 mt-8">
              
              <div className="flex items-center justify-between">
                <h3 className="text-2xl font-bold text-white flex items-center gap-3">
                  Audit Results
                  <span className="text-sm px-3 py-1 bg-white/10 rounded-full font-medium border border-white/5 text-slate-300">
                    {new Date().toLocaleDateString()}
                  </span>
                </h3>
                <button onClick={session.reset} className="text-indigo-400 hover:text-indigo-300 font-medium flex items-center gap-2 text-sm bg-indigo-500/10 px-4 py-2 rounded-full transition-colors">
                  New Audit
                </button>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-3 gap-6 text-left">
                
                {/* Executive Summary */}
                <div className={`md:col-span-3 rounded-3xl p-8 backdrop-blur-xl border relative overflow-hidden shadow-2xl
                  ${isCompliant ? 'bg-emerald-950/30 border-emerald-500/20' : 'bg-rose-950/30 border-rose-500/20'}`}>
                  <div className={`absolute top-0 right-0 w-64 h-64 blur-3xl opacity-20 pointer-events-none
                    ${isCompliant ? 'bg-emerald-500' : 'bg-rose-500'}`}></div>
                  
                  <div className="flex items-start gap-6 relative z-10">
                    <div className={`p-4 rounded-2xl ${isCompliant ? 'bg-emerald-500/20 text-emerald-400' : 'bg-rose-500/20 text-rose-400'}`}>
                      {isCompliant ? <ShieldCheck className="w-10 h-10" /> : <ShieldAlert className="w-10 h-10" />}
                    </div>
                    <div>
                      <h4 className="text-sm font-bold uppercase tracking-wider text-slate-400 mb-1">Executive Summary</h4>
                      <p className="text-3xl font-extrabold text-white">{parsed.executive}</p>
                    </div>
                  </div>
                </div>

                {/* Breakdown */}
                <div className="md:col-span-2 bg-slate-900/50 backdrop-blur-xl border border-white/10 rounded-3xl p-8 shadow-xl">
                  <h4 className="text-sm font-bold uppercase tracking-wider text-slate-400 mb-6 flex items-center gap-2">
                    <Layers className="w-4 h-4 text-indigo-400" /> Reconciliation Breakdown
                  </h4>
                  <div className="prose prose-invert prose-p:text-slate-300 prose-strong:text-white max-w-none text-lg">
                    <ReactMarkdown remarkPlugins={[remarkGfm]}>
                      {parsed.reconciliation}
                    </ReactMarkdown>
                  </div>
                </div>

                {/* Savings / Optimization */}
                <div className="bg-indigo-950/30 backdrop-blur-xl border border-indigo-500/20 rounded-3xl p-8 shadow-xl">
                  <h4 className="text-sm font-bold uppercase tracking-wider text-indigo-400 mb-6 flex items-center gap-2">
                    <DollarSign className="w-4 h-4" /> Optimization
                  </h4>
                  <div className="prose prose-invert prose-p:text-indigo-200 prose-strong:text-white text-md">
                    <ReactMarkdown remarkPlugins={[remarkGfm]}>
                      {parsed.optimization}
                    </ReactMarkdown>
                  </div>
                </div>

                {/* Logic Applied */}
                <div className="md:col-span-3 bg-slate-900/40 backdrop-blur-xl border border-white/5 rounded-3xl p-8">
                  <h4 className="text-sm font-bold uppercase tracking-wider text-slate-500 mb-4 flex items-center gap-2">
                    <Link2 className="w-4 h-4" /> Rulebook Logic Applied
                  </h4>
                  <div className="prose prose-invert prose-p:text-slate-400 prose-strong:text-slate-300 text-sm max-w-none">
                    <ReactMarkdown remarkPlugins={[remarkGfm]}>
                      {parsed.logic}
                    </ReactMarkdown>
                  </div>
                </div>

              </div>
            </div>
          )}

        </main>
      </div>
    </div>
  );
}
