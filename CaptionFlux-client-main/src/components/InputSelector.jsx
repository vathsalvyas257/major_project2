// src/components/InputSelector.jsx
import React, { useState } from "react";

// 🧠 Helper function: extract YouTube video ID from any format
function extractYouTubeId(url) {
  const regex =
    /(?:https?:\/\/)?(?:www\.)?(?:m\.)?(?:youtube\.com\/(?:watch\?.*v=|embed\/|v\/)|youtu\.be\/)([a-zA-Z0-9_-]{11})/;
  const match = url.match(regex);
  return match ? match[1] : null;
}


export default function InputSelector({ onReady }) {
  const [mode, setMode] = useState("link");
  const [url, setUrl] = useState("");
  const [file, setFile] = useState(null);
  const [status, setStatus] = useState("");

  const handleFileChange = (e) => setFile(e.target.files[0]);

  const handleGenerate = async () => {
    setStatus("Processing...");

    try {
      if (mode === "file" && file) {
        // ✅ File upload flow (unchanged)
        const formData = new FormData();
        formData.append("file", file);
        const res = await fetch("http://localhost:8000/upload", {
          method: "POST",
          body: formData,
        });

        if (!res.ok) {
          const text = await res.text().catch(() => "");
          setStatus("Upload failed: " + (text || res.statusText));
          return;
        }

        const data = await res.json().catch(() => null);

        if (data && data.success) {
          const blobUrl = URL.createObjectURL(file);
          onReady({ blobUrl, audioPath: data.audio_path, videoId: null });
          setStatus("Uploaded and ready to play.");
        } else {
          setStatus("Upload failed: " + (data?.error || "Unknown server error"));
        }

      } else if (mode === "link" && url) {
        // ✅ YouTube link flow
        const videoId = extractYouTubeId(url);
        if (!videoId) {
          setStatus("Invalid YouTube URL. Please check and try again.");
          return;
        }

        // Use GET for simple requests, but handle non-OK statuses and non-JSON replies.
        const res = await fetch(
          `http://localhost:8000/fetch?url=${encodeURIComponent(url)}`
        );

        // Read response text for better diagnostics (safe to call once)
        const respText = await res.text().catch(() => "");

        if (!res.ok) {
          console.error('Fetch /fetch failed', {
            status: res.status,
            statusText: res.statusText,
            body: respText,
            url: res.url,
          });
          const bodyPreview = respText ? respText.slice(0, 500) : res.statusText || 'No response body';
          setStatus(`Fetch failed: ${res.status} — ${bodyPreview}`);
          return;
        }

        // Try parse JSON; if parsing fails, log the text for debugging
        let data = null;
        try {
          data = JSON.parse(respText || "null");
        } catch (err) {
          console.error('Failed to parse JSON from /fetch:', { err, respText });
        }

        if (data && data.success) {
          // 🆕 Pass videoId along to CaptionPlayer
          onReady({ blobUrl: null, audioPath: data.audio_path, videoId });
          setStatus("Fetched audio and ready to play.");
        } else {
          console.error('Unexpected /fetch response', { data, respText });
          const serverMessage = data?.error || respText || 'Unknown server error';
          setStatus("Fetch failed: " + serverMessage);
        }

      } else {
        setStatus("Please provide valid input.");
      }
    } catch (error) {
      console.error('Network or unexpected error in handleGenerate:', error);
      setStatus("An error occurred: " + (error?.message || String(error)));
    }
  };

  return (
    <div className="w-full mt-10 text-white">
      <h2 className="text-[22px] font-bold tracking-tight px-4 pb-3 pt-5">
        Choose Your Input Method
      </h2>

      {/* Tabs with Animated Indicator */}
      <div className="relative px-4">
        <div className="flex gap-8 border-b border-[#314668] relative">
          <div
            className={`absolute bottom-0 h-[3px] bg-[#3c83f6] transition-all duration-300 ease-in-out ${
              mode === "link" ? "left-0 w-[150px]" : "left-[178px] w-[90px]"
            }`}
          ></div>

          <button
            onClick={() => setMode("link")}
            className={`pb-3 pt-4 font-bold text-sm transition-colors duration-300 ${
              mode === "link" ? "text-white" : "text-[#90a7cb]"
            }`}
          >
            Provide a link as input
          </button>
          <button
            onClick={() => setMode("file")}
            className={`pb-3 pt-4 font-bold text-sm transition-colors duration-300 ${
              mode === "file" ? "text-white" : "text-[#90a7cb]"
            }`}
          >
            Upload a file
          </button>
        </div>
      </div>

      {/* Input Field Section */}
      <div className="flex flex-wrap items-end gap-4 px-4 py-4">
        {mode === "link" ? (
          <input
            type="text"
            placeholder="Enter YouTube URL"
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            className="w-full sm:w-[480px] h-14 bg-[#223149] text-white rounded-lg p-4 placeholder-[#90a7cb]"
          />
        ) : (
          <input
            type="file"
            onChange={handleFileChange}
            className="w-full sm:w-[480px] text-[#90a7cb] bg-[#223149] rounded-lg p-3 cursor-pointer"
          />
        )}
      </div>

      {/* Generate Button */}
      <div className="flex justify-center px-4 py-3">
        <button
          onClick={handleGenerate}
          className="h-12 px-5 bg-[#3c83f6] text-white text-base font-bold rounded-lg hover:brightness-110 transition"
        >
          Generate
        </button>
      </div>

      {/* Status */}
      {status && (
        <p className="text-center text-[#90a7cb] text-sm mt-2">{status}</p>
      )}
    </div>
  );
}
