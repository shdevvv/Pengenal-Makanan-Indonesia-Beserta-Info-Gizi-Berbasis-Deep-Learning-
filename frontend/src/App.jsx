import {
  AlertCircle,
  AlertTriangle,
  ArrowUpRight,
  Camera,
  Check,
  CheckCircle2,
  ChevronDown,
  CircleHelp,
  CloudUpload,
  Download,
  Eye,
  FileImage,
  FolderOpen,
  Info,
  LoaderCircle,
  RotateCcw,
  Sparkles,
  ThumbsDown,
  ThumbsUp,
  Utensils,
  X,
} from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";

import sampleBakso from "../../assets/samples/sample_bakso.jpg";
import sampleNonfood from "../../assets/samples/sample_nonfood.jpg";
import sampleRendang from "../../assets/samples/sample_rendang.jpg";
import sampleSoto from "../../assets/samples/sample_soto.jpg";
import {
  analyzePhoto,
  getFeedbackExportUrl,
  getGradcam,
  getHealth,
  getNutrition,
  sendFeedback,
} from "./api.js";

const CLASSES = [
  "Bakso",
  "Bebek Betutu",
  "Gado-gado",
  "Gudeg",
  "Nasi Goreng",
  "Pempek",
  "Rawon",
  "Rendang",
  "Sate",
  "Soto",
];

const SAMPLES = [
  {
    id: "rendang",
    name: "Rendang",
    food: "Rendang",
    confidence: 0.924,
    imageUrl: sampleRendang,
  },
  {
    id: "soto",
    name: "Soto",
    food: "Soto",
    confidence: 0.867,
    imageUrl: sampleSoto,
  },
  {
    id: "bakso",
    name: "Bakso",
    food: "Bakso",
    confidence: 0.892,
    imageUrl: sampleBakso,
  },
  {
    id: "nonfood",
    name: "Bukan Makanan",
    food: "Gado-gado",
    confidence: 0.34,
    imageUrl: sampleNonfood,
  },
];

const PORTIONS = [
  { grams: 50, label: "Kecil (50 g)" },
  { grams: 100, label: "Standar TKPI (100 g)" },
  { grams: 150, label: "Sedang (150 g)" },
  { grams: 200, label: "Besar (200 g)" },
];
const NUTRIENTS = [
  ["energi", "Energi", "kkal"],
  ["protein", "Protein", "g"],
  ["lemak", "Lemak", "g"],
  ["karbohidrat", "Karbohidrat", "g"],
  ["serat", "Serat", "g"],
];

function formatBytes(bytes) {
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(0)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function App() {
  const [health, setHealth] = useState(null);
  const [healthError, setHealthError] = useState("");
  const [pageError, setPageError] = useState("");
  const [analysisError, setAnalysisError] = useState("");
  const [file, setFile] = useState(null);
  const [activeSample, setActiveSample] = useState(SAMPLES[0]);
  const [result, setResult] = useState(null);
  const [source, setSource] = useState("");
  const [portion, setPortion] = useState(100);
  const [customPortion, setCustomPortion] = useState("");
  const [nutrition, setNutrition] = useState(null);
  const [nutritionError, setNutritionError] = useState("");
  const [busy, setBusy] = useState(false);
  const [feedbackBusy, setFeedbackBusy] = useState(false);
  const [feedbackMessage, setFeedbackMessage] = useState("");
  const [feedbackError, setFeedbackError] = useState("");
  const [correctionOpen, setCorrectionOpen] = useState(false);
  const [actualLabel, setActualLabel] = useState("");
  const [otherLabel, setOtherLabel] = useState("");
  const [comment, setComment] = useState("");
  const [showClasses, setShowClasses] = useState(false);
  const [showGradcam, setShowGradcam] = useState(false);
  const [gradcam, setGradcam] = useState("");
  const [gradcamError, setGradcamError] = useState("");
  const [dragging, setDragging] = useState(false);
  const fileInputRef = useRef(null);
  const cameraInputRef = useRef(null);
  const [previewUrl, setPreviewUrl] = useState("");
  const isAdmin =
    typeof window !== "undefined" &&
    new URLSearchParams(window.location.search).get("admin") === "1";
  const selectedPortion = customPortion
    ? Number(customPortion)
    : portion;

  const refreshHealth = useCallback(async () => {
    try {
      const data = await getHealth();
      setHealth(data);
      setHealthError("");
    } catch (error) {
      setHealth(null);
      setHealthError(error.message);
    }
  }, []);

  useEffect(() => {
    if (!file) {
      setPreviewUrl("");
      return undefined;
    }
    const url = URL.createObjectURL(file);
    setPreviewUrl(url);
    return () => URL.revokeObjectURL(url);
  }, [file]);

  useEffect(() => {
    refreshHealth();
  }, [refreshHealth]);

  useEffect(() => {
    if (!result?.is_confident) {
      setNutrition(null);
      return undefined;
    }
    let active = true;
    setNutrition(null);
    setNutritionError("");
    getNutrition(result.label, selectedPortion)
      .then((data) => {
        if (active) setNutrition(data);
      })
      .catch((error) => {
        if (active) setNutritionError(error.message);
      });
    return () => {
      active = false;
    };
  }, [result, selectedPortion]);

  useEffect(() => {
    const sampleId = !file ? activeSample?.id : null;
    if (!showGradcam || (!file && !sampleId) || result?.is_simulation) {
      setGradcam("");
      setGradcamError("");
      return undefined;
    }
    let active = true;
    setGradcam("");
    setGradcamError("");
    getGradcam({ file, sampleId })
      .then((data) => {
        if (active) setGradcam(`data:image/jpeg;base64,${data.image_base64}`);
      })
      .catch((error) => {
        if (active) setGradcamError(error.message);
      });
    return () => {
      active = false;
    };
  }, [showGradcam, file, activeSample, result]);

  const resetResult = useCallback(() => {
    setResult(null);
    setSource("");
    setAnalysisError("");
    setNutrition(null);
    setFeedbackMessage("");
    setFeedbackError("");
    setCorrectionOpen(false);
    setShowGradcam(false);
    setGradcam("");
  }, []);

  const chooseFile = useCallback(
    (nextFile) => {
      if (!nextFile) return;
      const allowedTypes = ["image/jpeg", "image/png"];
      if (!allowedTypes.includes(nextFile.type)) {
        setPageError("Pilih foto berformat JPG, JPEG, atau PNG.");
        return;
      }
      setPageError("");
      setFile(nextFile);
      setActiveSample(null);
      resetResult();
    },
    [resetResult],
  );

  const selectSample = (sample) => {
    setFile(null);
    setActiveSample(sample);
    resetResult();
    if (fileInputRef.current) fileInputRef.current.value = "";
    if (cameraInputRef.current) cameraInputRef.current.value = "";
  };

  const clearPhoto = () => {
    setFile(null);
    setActiveSample(null);
    resetResult();
    if (fileInputRef.current) fileInputRef.current.value = "";
    if (cameraInputRef.current) cameraInputRef.current.value = "";
  };

  const handleDrop = (event) => {
    event.preventDefault();
    setDragging(false);
    chooseFile(event.dataTransfer.files?.[0]);
  };

  const handleAnalyze = async () => {
    setBusy(true);
    setPageError("");
    setAnalysisError("");
    setFeedbackError("");
    setFeedbackMessage("");
    setResult(null);
    try {
      const prediction = await analyzePhoto({
        file,
        sampleId: !file ? activeSample?.id : null,
        demo: file
          ? null
          : activeSample
            ? {
                food: activeSample.food,
                confidence: activeSample.confidence,
              }
            : null,
      });
      setResult(prediction);
      setSource(
        file
          ? `unggah:${file.name}`
          : `contoh:${activeSample?.name ?? "tidak diketahui"}`,
      );
    } catch (error) {
      setAnalysisError(error.message);
    } finally {
      setBusy(false);
    }
  };

  const submitFeedback = async (correct) => {
    if (!result) return;
    const label =
      actualLabel === "Lainnya" ? otherLabel.trim() : actualLabel;
    if (!correct && !label) {
      setFeedbackError("Isi nama makanan sebenarnya terlebih dahulu.");
      return;
    }
    setFeedbackBusy(true);
    setFeedbackError("");
    try {
      await sendFeedback({
        source,
        prediction: result.label,
        confidence: result.confidence,
        correct,
        actual_label: correct ? "" : label,
        comment: correct ? "" : comment.trim(),
      });
      setFeedbackMessage("Terima kasih, umpan balik berhasil disimpan.");
      setCorrectionOpen(false);
      setComment("");
    } catch (error) {
      setFeedbackError(error.message);
    } finally {
      setFeedbackBusy(false);
    }
  };

  const activeImageName = file?.name ?? activeSample?.name ?? "";
  const canAnalyze = Boolean(file || activeSample);
  const isConfident = Boolean(result?.is_confident);
  const customPortionValid =
    Number.isFinite(selectedPortion) && selectedPortion > 0;

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <div className="brand-mark" aria-hidden="true">
            <Utensils size={21} strokeWidth={2.2} />
          </div>
          <div className="brand-copy">
            <div className="brand-title-line">
              <span className="brand-name">NusaGizi AI</span>
              <span className="version-pill">v1.0 · TKPI</span>
            </div>
            <p>Pengenal Makanan Indonesia &amp; Perkiraan Gizi Kemenkes</p>
          </div>
        </div>
        <button
          className="button button-soft topbar-action"
          onClick={() => setShowClasses(true)}
        >
          <Utensils size={15} />
          Lihat Daftar 10 Makanan
        </button>
      </header>

      <main className="workspace">
        {healthError && (
          <div className="connection-alert">
            <AlertCircle size={16} />
            <span>
              Backend API belum merespons. Analisis tidak dapat dijalankan.
              <small>{healthError}</small>
            </span>
            <button
              className="button button-outline connection-retry"
              onClick={refreshHealth}
            >
              Cek Lagi
            </button>
          </div>
        )}
        {health && !health.model_available && (
          <div className="simulation-banner">
            <Sparkles size={16} />
            <span>
              Mode demo aktif — foto contoh memakai simulasi. Foto unggahan
              memerlukan model terlatih.
              {health.model_error && <small>{health.model_error}</small>}
            </span>
          </div>
        )}

        <div className="main-grid">
          <section className="left-column" aria-label="Input dan pratinjau foto">
            <article className="panel upload-panel">
              <div className="source-options-row">
                <article className="panel sample-panel">
                  <div className="panel-title-row">
                    <h2>Coba Foto Contoh</h2>
                    <span className="eyebrow">4 PILIHAN</span>
                  </div>
                  <div className="sample-grid">
                    {SAMPLES.map((sample) => (
                      <button
                        key={sample.name}
                        className={`sample-card ${activeSample?.name === sample.name ? "sample-selected" : ""}`}
                        onClick={() => selectSample(sample)}
                      >
                        <span className="sample-thumb">
                          <img
                            src={sample.imageUrl}
                            alt={`Contoh ${sample.name}`}
                          />
                        </span>
                        <span className="sample-name">{sample.name}</span>
                      </button>
                    ))}
                  </div>
                </article>

                <div className="upload-source">
                  <div className="section-heading">
                    <div>
                      <h1>Unggah Foto Makanan</h1>
                      <p>
                        Pilih foto hidangan dari galeri atau kamera untuk
                        mengenali jenis makanan dan menghitung gizinya.
                      </p>
                    </div>
                  </div>

                  <div
                    className={`dropzone ${dragging ? "dropzone-active" : ""}`}
                    onDragEnter={(event) => {
                      event.preventDefault();
                      setDragging(true);
                    }}
                    onDragOver={(event) => event.preventDefault()}
                    onDragLeave={(event) => {
                      if (!event.currentTarget.contains(event.relatedTarget)) {
                        setDragging(false);
                      }
                    }}
                    onDrop={handleDrop}
                  >
                    <span className="drop-icon">
                      <CloudUpload size={23} />
                    </span>
                    <strong>Seret &amp; lepas foto makanan di sini</strong>
                    <span className="drop-hint">Format JPG, JPEG, PNG</span>
                    <div className="drop-actions">
                      <button
                        className="button button-outline"
                        onClick={() => fileInputRef.current?.click()}
                      >
                        <FolderOpen size={15} />
                        Pilih File
                      </button>
                      <button
                        className="button button-outline"
                        onClick={() => cameraInputRef.current?.click()}
                      >
                        <Camera size={15} />
                        Ambil dari Kamera
                      </button>
                    </div>
                    <input
                      ref={fileInputRef}
                      hidden
                      type="file"
                      accept="image/jpeg,image/png,.jpg,.jpeg,.png"
                      onChange={(event) => chooseFile(event.target.files?.[0])}
                    />
                    <input
                      ref={cameraInputRef}
                      hidden
                      type="file"
                      accept="image/jpeg,image/png"
                      capture="environment"
                      onChange={(event) => chooseFile(event.target.files?.[0])}
                    />
                  </div>
                </div>
              </div>
              {pageError && (
                <div className="inline-error">
                  <AlertCircle size={15} />
                  {pageError}
                </div>
              )}

              {activeImageName ? (
                <div className="preview-area">
                  <div className="preview-meta">
                    <span className="file-chip">
                      <FileImage size={14} />
                      <span>
                        {file
                          ? `${file.name} (${formatBytes(file.size)})`
                          : `${activeSample.name} · foto contoh`}
                      </span>
                      <button
                        className="icon-button chip-close"
                        aria-label="Hapus foto terpilih"
                        onClick={clearPhoto}
                      >
                        <X size={14} />
                      </button>
                    </span>
                    <button
                      className={`button button-chip ${showGradcam ? "chip-active" : ""}`}
                      onClick={() => setShowGradcam((value) => !value)}
                      disabled={(!file && !activeSample) || !health?.model_available}
                      title={
                        !health?.model_available
                          ? "Grad-CAM memerlukan model terlatih"
                          : "Tampilkan Grad-CAM"
                      }
                    >
                      <Eye size={14} />
                      Grad-CAM
                    </button>
                  </div>

                  <div className="photo-frame">
                    {file ? (
                      <img src={previewUrl} alt="Pratinjau foto makanan" />
                    ) : (
                      <img
                        src={activeSample.imageUrl}
                        alt={`Foto contoh ${activeSample.name}`}
                      />
                    )}
                    {gradcam && (
                      <img
                        className="gradcam-image"
                        src={gradcam}
                        alt="Overlay visualisasi Grad-CAM"
                      />
                    )}
                    {showGradcam && gradcamError && (
                      <div className="image-overlay-note">{gradcamError}</div>
                    )}
                    {showGradcam && !gradcam && !gradcamError && file && (
                      <div className="image-overlay-note">
                        <LoaderCircle className="spin" size={16} />
                        Membuat visualisasi...
                      </div>
                    )}
                  </div>
                  <button
                    className="button button-primary analyze-button"
                    onClick={handleAnalyze}
                    disabled={!canAnalyze || busy}
                  >
                    {busy ? (
                      <LoaderCircle className="spin" size={17} />
                    ) : (
                      <Sparkles size={16} />
                    )}
                    {busy ? "Menganalisis..." : "Analisis Makanan"}
                  </button>
                </div>
              ) : (
                <div className="empty-preview">
                  <FileImage size={25} />
                  <p>
                    Belum ada foto dipilih. Unggah foto, gunakan kamera, atau
                    pilih foto contoh di atas.
                  </p>
                </div>
              )}
            </article>

            <aside className="tip-card">
              <span className="tip-icon">
                <Info size={17} />
              </span>
              <p>
                <strong>Petunjuk foto:</strong> Fokus pada satu hidangan utama,
                ambil dari sudut atas atau samping, dan pastikan pencahayaan
                cukup.
              </p>
            </aside>
          </section>

          <section className="right-column" aria-label="Hasil dan informasi gizi">
            {analysisError ? (
              <article className="panel analysis-error-card" role="alert">
                <div className="analysis-error-heading">
                  <span className="analysis-error-icon">
                    <AlertTriangle size={18} />
                  </span>
                  <div>
                    <h2>Analisis belum berhasil</h2>
                    <p>{analysisError}</p>
                  </div>
                </div>
                <button
                  className="button button-outline"
                  onClick={handleAnalyze}
                  disabled={busy}
                >
                  {busy ? "Mencoba lagi..." : "Coba lagi"}
                </button>
              </article>
            ) : result ? (
              isConfident ? (
                <ResultCard
                  result={result}
                  health={health}
                  onClasses={() => setShowClasses(true)}
                />
              ) : (
                <UncertainCard
                  result={result}
                  onClasses={() => setShowClasses(true)}
                  onRetry={clearPhoto}
                />
              )
            ) : (
              <article className="panel result-empty-card">
                <div className="result-empty-heading">
                  <div className="result-empty-icon">
                    <Sparkles size={20} />
                  </div>
                  <div>
                    <span className="eyebrow">HASIL ANALISIS</span>
                    <h2>Hasil Identifikasi</h2>
                    <p>
                      Hasil akan ditampilkan di sini setelah foto dianalisis.
                    </p>
                  </div>
                </div>
                <div className="result-placeholder-main">
                  <span className="eyebrow">PREDIKSI UTAMA</span>
                  <strong>
                    {busy ? "Sedang menganalisis..." : "Menunggu analisis"}
                  </strong>
                  <span aria-live="polite">
                    {busy
                      ? "Mohon tunggu, hasil akan muncul setelah proses selesai."
                      : "Pilih foto di kiri, lalu klik “Analisis Makanan”."}
                  </span>
                </div>
                <div className="result-placeholder-stats">
                  <div>
                    <span>Keyakinan model</span>
                    <strong>—</strong>
                  </div>
                  <div>
                    <span>Status foto</span>
                    <strong>Belum dianalisis</strong>
                  </div>
                </div>
                <div className="result-placeholder-top3">
                  <div className="panel-title-row">
                    <h3>Tiga Prediksi Teratas</h3>
                    <span className="eyebrow">AKAN MUNCUL</span>
                  </div>
                  {[1, 2, 3].map((item) => (
                    <div className="placeholder-prediction" key={item}>
                      <span className="placeholder-rank">{item}</span>
                      <span className="placeholder-bar" />
                      <span className="placeholder-score">—</span>
                    </div>
                  ))}
                </div>
              </article>
            )}

            {isConfident && (
              <NutritionCard
                result={result}
                portion={portion}
                setPortion={(value) => {
                  setPortion(value);
                  setCustomPortion("");
                }}
                customPortion={customPortion}
                setCustomPortion={(value) => {
                  setCustomPortion(value);
                }}
                nutrition={nutrition}
                loading={!nutrition && !nutritionError}
                error={nutritionError}
                portionValid={customPortionValid}
              />
            )}

            {isConfident && (
              <FeedbackCard
                busy={feedbackBusy}
                message={feedbackMessage}
                error={feedbackError}
                correctionOpen={correctionOpen}
                setCorrectionOpen={(open) => {
                  setCorrectionOpen(open);
                  setFeedbackError("");
                  setFeedbackMessage("");
                }}
                actualLabel={actualLabel}
                setActualLabel={setActualLabel}
                otherLabel={otherLabel}
                setOtherLabel={setOtherLabel}
                comment={comment}
                setComment={setComment}
                onAnswer={submitFeedback}
                isAdmin={isAdmin}
              />
            )}

            {!isConfident && isAdmin && (
              <article className="panel admin-export-card">
                <div>
                  <strong>Mode Admin (?admin=1)</strong>
                  <p>Unduh seluruh catatan user testing dari server.</p>
                </div>
                <a
                  className="button button-outline"
                  href={getFeedbackExportUrl()}
                  download="feedback_log.csv"
                >
                  <Download size={15} />
                  Unduh log umpan balik (CSV)
                </a>
              </article>
            )}

            <div className="limit-note">
              <CircleHelp size={15} />
              <span>
                Hanya mengenali 10 kelas makanan. Satu foto diasumsikan
                menampilkan satu hidangan; hasil gizi adalah estimasi, bukan
                hasil penimbangan atau saran medis/diet.
              </span>
            </div>
          </section>
        </div>
      </main>

      {showClasses && (
        <div
          className="modal-backdrop"
          role="presentation"
          onMouseDown={(event) => {
            if (event.target === event.currentTarget) setShowClasses(false);
          }}
        >
          <section
            className="class-modal"
            role="dialog"
            aria-modal="true"
            aria-labelledby="class-modal-title"
          >
            <div className="modal-heading">
              <div>
                <span className="eyebrow">KELAS PENGENALAN</span>
                <h2 id="class-modal-title">10 Makanan yang Dikenali</h2>
              </div>
              <button
                className="icon-button modal-close"
                aria-label="Tutup"
                onClick={() => setShowClasses(false)}
              >
                <X size={18} />
              </button>
            </div>
            <p>
              Model dirancang untuk mengenali makanan dari dataset Indonesian
              Food Image. Hidangan di luar daftar ini mungkin tidak dikenali.
            </p>
            <ol className="class-list">
              {CLASSES.map((name) => (
                <li key={name}>
                  <span>{name}</span>
                  <CheckCircle2 size={15} />
                </li>
              ))}
            </ol>
          </section>
        </div>
      )}
    </div>
  );
}

function ResultCard({ result, health, onClasses }) {
  return (
    <article className="panel result-card">
      <div className="result-heading">
        <div>
          <div className="result-status-line">
            <span className="status-pill">
              <CheckCircle2 size={13} />
              Prediksi Yakin
            </span>
            <span className="threshold-note">
              Ambang batas: {health?.threshold ? `${health.threshold * 100}%` : "50%"}
            </span>
          </div>
          <h2 className="food-result">{result.label}</h2>
          {result.is_simulation && (
            <span className="simulation-caption">Hasil simulasi untuk demo</span>
          )}
        </div>
        <div className="confidence-box">
          <span>Keyakinan Model</span>
          <strong>{result.confidence.toFixed(1)}%</strong>
        </div>
      </div>
      <div className="top-predictions">
        <div className="panel-title-row">
          <h3>Tiga Prediksi Teratas</h3>
          <button className="text-button" onClick={onClasses}>
            Daftar kelas <ArrowUpRight size={13} />
          </button>
        </div>
        <div className="prediction-list">
          {result.top3.map((item, index) => (
            <div className="prediction-item" key={item.label}>
              <div className="prediction-line">
                <span>
                  <b>{index + 1}.</b> {item.label}:
                </span>
                <span className="prediction-score">{item.score.toFixed(1)}%</span>
              </div>
              <div className="progress-track">
                <span
                  className={index === 0 ? "progress-fill primary-fill" : "progress-fill"}
                  style={{ width: `${Math.min(item.score, 100)}%` }}
                />
              </div>
            </div>
          ))}
        </div>
      </div>
    </article>
  );
}

function UncertainCard({ result, onClasses, onRetry }) {
  return (
    <article className="panel uncertain-card">
      <div className="uncertain-banner">
        <span className="uncertain-icon">
          <AlertTriangle size={20} />
        </span>
        <div>
          <h2>Makanan tidak dikenali dengan yakin</h2>
          <p>
            Keyakinan tertinggi: {result.confidence.toFixed(1)}% · di bawah
            ambang batas 50%
          </p>
          {result.is_simulation && (
            <small>Ini adalah hasil simulasi untuk skenario demo.</small>
          )}
        </div>
      </div>
      <h3>Kemungkinan penyebab</h3>
      <ul className="reason-list">
        <li>Foto bukan makanan atau hidangan di luar 10 kelas yang dikenali.</li>
        <li>Foto berisi lebih dari satu hidangan utama.</li>
        <li>Foto buram, gelap, atau sudut pengambilan kurang jelas.</li>
      </ul>
      <div className="uncertain-actions">
        <button className="button button-primary" onClick={onRetry}>
          <RotateCcw size={15} />
          Coba Foto Lain
        </button>
        <button className="button button-soft" onClick={onClasses}>
          <Utensils size={15} />
          Lihat Daftar Makanan
        </button>
      </div>
    </article>
  );
}

function NutritionCard({
  result,
  portion,
  setPortion,
  customPortion,
  setCustomPortion,
  nutrition,
  loading,
  error,
  portionValid,
}) {
  const values = nutrition?.nutrients ?? {};
  return (
    <article className="panel nutrition-card">
      <div className="nutrition-heading">
        <div>
          <h2>Perkiraan Nilai Gizi</h2>
          <p>
            Referensi: TKPI Kemenkes (Panganku)
            {nutrition?.kode_tkpi ? ` · Kode Bahan: ${nutrition.kode_tkpi}` : ""}
          </p>
        </div>
        <span className="verified-pill">
          <CheckCircle2 size={13} />
          Data TKPI
        </span>
      </div>

      <div className="portion-control">
        <strong>Perkiraan porsi (opsional):</strong>
        <div className="portion-options">
          {PORTIONS.map(({ grams, label }) => (
            <button
              className={`portion-pill ${portion === grams && !customPortion ? "portion-active" : ""}`}
              key={grams}
              onClick={() => setPortion(grams)}
            >
              {label}
            </button>
          ))}
          <label className="custom-portion">
            <input
              type="number"
              min="10"
              max="5000"
              step="10"
              placeholder="Lainnya"
              value={customPortion}
              onChange={(event) => setCustomPortion(event.target.value)}
            />
            <span>g</span>
          </label>
        </div>
      </div>

      {error ? (
        <div className="inline-error">
          <AlertCircle size={15} />
          {error}
        </div>
      ) : (
        <div className="nutrition-table-wrap">
          <table className="nutrition-table">
            <thead>
              <tr>
                <th>Kandungan Gizi</th>
                <th>Per 100 g</th>
                <th>Porsi Dipilih ({portionValid ? `${customPortion || portion} g` : "—"})</th>
              </tr>
            </thead>
            <tbody>
              {NUTRIENTS.map(([key, label, unit]) => {
                const per100 = values[key]?.per_100g;
                const selected = values[key]?.portion;
                return (
                  <tr key={key}>
                    <td>{label}</td>
                    <td>{per100 == null ? "—" : `${Number(per100).toFixed(1)} ${unit}`}</td>
                    <td className="selected-nutrient">
                      {loading
                        ? "…"
                        : selected == null
                          ? "—"
                          : `${Number(selected).toFixed(1)} ${unit}`}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
          {!nutrition?.available && !loading && (
            <p className="missing-data">
              Data gizi {result.label} belum diisi di CSV TKPI.
            </p>
          )}
        </div>
      )}

      <div className="nutrition-note">
        <Info size={15} />
        <span>
          AI hanya mengenali jenis makanan dari foto dan belum dapat mendeteksi
          berat porsi otomatis. Nilai gizi dihitung dari kelipatan standar
          TKPI per 100 g, bukan hasil penimbangan atau saran medis/diet.
        </span>
      </div>
    </article>
  );
}

function FeedbackCard({
  busy,
  message,
  error,
  correctionOpen,
  setCorrectionOpen,
  actualLabel,
  setActualLabel,
  otherLabel,
  setOtherLabel,
  comment,
  setComment,
  onAnswer,
  isAdmin,
}) {
  return (
    <article className="panel feedback-card">
      <div className="feedback-heading">
        <div>
          <h2>Umpan Balik Pengguna</h2>
          <p>Apakah tebakan model sesuai dengan makanan pada foto?</p>
        </div>
        <span className="feedback-file">feedback_log.csv</span>
      </div>
      <div className="feedback-actions">
        <button
          className="button button-soft"
          disabled={busy}
          onClick={() => onAnswer(true)}
        >
          <ThumbsUp size={15} />
          Ya, Benar
        </button>
        <button
          className="button button-outline"
          disabled={busy}
          onClick={() => {
            setCorrectionOpen(true);
          }}
        >
          <ThumbsDown size={15} />
          Tidak, Salah
        </button>
        {isAdmin && (
          <a
            className="button button-outline admin-download-btn"
            href={getFeedbackExportUrl()}
            download="feedback_log.csv"
          >
            <Download size={15} />
            Unduh log umpan balik (CSV)
          </a>
        )}
      </div>

      {correctionOpen && (
        <div className="correction-form">
          <label>
            Makanan sebenarnya
            <span className="select-wrap">
              <select
                value={actualLabel}
                onChange={(event) => setActualLabel(event.target.value)}
              >
                <option value="">Pilih makanan...</option>
                {CLASSES.map((name) => (
                  <option key={name} value={name}>
                    {name}
                  </option>
                ))}
                <option value="Lainnya">Lainnya</option>
              </select>
              <ChevronDown size={15} />
            </span>
          </label>
          {actualLabel === "Lainnya" && (
            <label>
              Nama makanan
              <input
                value={otherLabel}
                onChange={(event) => setOtherLabel(event.target.value)}
                placeholder="Ketik nama makanan"
                maxLength={120}
              />
            </label>
          )}
          <label>
            Komentar (opsional)
            <input
              value={comment}
              onChange={(event) => setComment(event.target.value)}
              placeholder="Contoh: foto buram atau kuah gelap"
              maxLength={1000}
            />
          </label>
          <div className="form-actions">
            {error && <span className="form-error">{error}</span>}
            <button
              className="button button-primary"
              disabled={busy || !actualLabel || (actualLabel === "Lainnya" && !otherLabel.trim())}
              onClick={() => onAnswer(false)}
            >
              {busy ? <LoaderCircle className="spin" size={15} /> : <Check size={15} />}
              Kirim Umpan Balik
            </button>
          </div>
        </div>
      )}

      {message && (
        <div className="feedback-success">
          <CheckCircle2 size={15} />
          {message}
        </div>
      )}
      {!correctionOpen && error && <div className="feedback-error">{error}</div>}
    </article>
  );
}

export default App;
