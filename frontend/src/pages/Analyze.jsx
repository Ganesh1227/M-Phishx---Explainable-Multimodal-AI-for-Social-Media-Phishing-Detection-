import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { analyzeFull } from "../services/api.js";

const initialProfile = {
  username: "",
  account_age_days: "",
  followers: "",
  following: "",
  posts: "",
  verified: false,
  bio_present: false,
};

export default function Analyze() {
  const [profile, setProfile] = useState(initialProfile);
  const [message, setMessage] = useState("");
  const [url, setUrl] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const navigate = useNavigate();

  const updateProfile = (key, value) => setProfile((p) => ({ ...p, [key]: value }));

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const payload = {
        profile: {
          ...profile,
          account_age_days: Number(profile.account_age_days) || 0,
          followers: Number(profile.followers) || 0,
          following: Number(profile.following) || 0,
          posts: Number(profile.posts) || 0,
        },
        message,
        url,
      };
      const res = await analyzeFull(payload);
      navigate(`/result/${res.data.analysis_id}`);
    } catch (err) {
      const detail = err?.response?.data?.detail;
      setError(typeof detail === "string" ? detail : "Analysis failed. Please check your inputs and try again.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      <h1>Analyze</h1>
      <form onSubmit={handleSubmit}>
        <div className="grid grid-3">
          <div className="panel">
            <h2>Sender Profile</h2>
            <label>Username</label>
            <input type="text" value={profile.username} onChange={(e) => updateProfile("username", e.target.value)} placeholder="e.g. john_doe92" />
            <label>Account age (days)</label>
            <input type="number" min="0" value={profile.account_age_days} onChange={(e) => updateProfile("account_age_days", e.target.value)} />
            <label>Followers</label>
            <input type="number" min="0" value={profile.followers} onChange={(e) => updateProfile("followers", e.target.value)} />
            <label>Following</label>
            <input type="number" min="0" value={profile.following} onChange={(e) => updateProfile("following", e.target.value)} />
            <label>Posts</label>
            <input type="number" min="0" value={profile.posts} onChange={(e) => updateProfile("posts", e.target.value)} />
            <div className="checkbox-row">
              <input type="checkbox" id="verified" checked={profile.verified} onChange={(e) => updateProfile("verified", e.target.checked)} />
              <label htmlFor="verified">Verified account</label>
            </div>
            <div className="checkbox-row">
              <input type="checkbox" id="bio" checked={profile.bio_present} onChange={(e) => updateProfile("bio_present", e.target.checked)} />
              <label htmlFor="bio">Bio present</label>
            </div>
          </div>

          <div className="panel">
            <h2>Message</h2>
            <label>Message text</label>
            <textarea rows={10} value={message} onChange={(e) => setMessage(e.target.value)} placeholder="Paste the suspicious message here…" maxLength={5000} />
            <div style={{ fontSize: 12, color: "var(--text-dim)", marginTop: 6 }}>{message.length}/5000</div>
          </div>

          <div className="panel">
            <h2>URL</h2>
            <label>Link included in the message</label>
            <input type="text" value={url} onChange={(e) => setUrl(e.target.value)} placeholder="e.g. http://secure-login.example.tk/verify" maxLength={2048} />
            <div style={{ fontSize: 12, color: "var(--text-dim)", marginTop: 6 }}>
              The URL is never visited — only parsed as a string.
            </div>
          </div>
        </div>

        {error && <div className="error-box">{error}</div>}

        <button className="btn" type="submit" disabled={loading}>
          {loading ? "Analyzing…" : "Analyze Phishing Risk"}
        </button>
      </form>
    </div>
  );
}
