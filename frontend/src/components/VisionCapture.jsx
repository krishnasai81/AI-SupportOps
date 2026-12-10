import { useEffect, useRef, useState } from "react";
import { Camera, CameraOff, ImagePlus, RotateCcw } from "lucide-react";

const BUILT_IN_CAMERA_HINTS = /integrated|built.?in|internal|laptop|notebook|user.?facing|front.?camera|hd webcam|webcam/i;
const PHONE_OR_VIRTUAL_HINTS = /phone|link camera|droidcam| iriun|epoccam|virtual|obs camera/i;

function choosePreferredCamera(devices) {
  const cameras = devices.filter(device => device.kind === "videoinput");
  if (!cameras.length) return "";
  const builtIn = cameras.find(device => BUILT_IN_CAMERA_HINTS.test(device.label) && !PHONE_OR_VIRTUAL_HINTS.test(device.label));
  const nonPhone = cameras.find(device => !PHONE_OR_VIRTUAL_HINTS.test(device.label));
  return (builtIn || nonPhone || cameras[0]).deviceId;
}

export default function VisionCapture({ onImageChange }) {
  const videoRef = useRef(null);
  const [stream, setStream] = useState(null);
  const [devices, setDevices] = useState([]);
  const [selectedDeviceId, setSelectedDeviceId] = useState("");
  const [preview, setPreview] = useState("");
  const [error, setError] = useState("");
  const [cameraBusy, setCameraBusy] = useState(false);

  useEffect(() => {
    if (videoRef.current && stream) {
      videoRef.current.srcObject = stream;
      videoRef.current.play().catch(() => {});
    }
  }, [stream]);

  useEffect(() => () => {
    if (stream) stream.getTracks().forEach(track => track.stop());
  }, [stream]);

  useEffect(() => () => { if (preview) URL.revokeObjectURL(preview); }, [preview]);

  async function refreshCameras() {
    const allDevices = await navigator.mediaDevices.enumerateDevices();
    const cameras = allDevices.filter(device => device.kind === "videoinput");
    setDevices(cameras);
    return cameras;
  }

  async function startCamera(requestedDeviceId = "") {
    setError("");
    setCameraBusy(true);
    try {
      if (!navigator.mediaDevices?.getUserMedia || !navigator.mediaDevices?.enumerateDevices) {
        throw new Error("Camera access requires HTTPS or localhost and a supported browser.");
      }

      // Ask for permission first so the browser reveals camera labels and device IDs.
      const permissionStream = await navigator.mediaDevices.getUserMedia({ video: true, audio: false });
      permissionStream.getTracks().forEach(track => track.stop());

      const cameras = await refreshCameras();
      if (!cameras.length) throw new Error("No camera was detected. Connect or enable a camera and try again.");

      const targetId = requestedDeviceId || selectedDeviceId || choosePreferredCamera(cameras);
      const target = cameras.find(camera => camera.deviceId === targetId) || cameras.find(camera => camera.deviceId === choosePreferredCamera(cameras)) || cameras[0];
      setSelectedDeviceId(target.deviceId);

      const media = await navigator.mediaDevices.getUserMedia({
        video: {
          deviceId: { exact: target.deviceId },
          width: { ideal: 1280 },
          height: { ideal: 720 },
        },
        audio: false,
      });
      setStream(media);
    } catch (err) {
      setError(err.name === "NotAllowedError"
        ? "Camera permission was denied. Allow camera access for this site in your browser settings."
        : err.message || "Unable to access the selected camera.");
    } finally {
      setCameraBusy(false);
    }
  }

  function stopCamera() {
    if (stream) stream.getTracks().forEach(track => track.stop());
    setStream(null);
  }

  function setSelected(file) {
    if (!file) return;
    if (!["image/jpeg", "image/png", "image/webp"].includes(file.type)) {
      setError("Choose a JPEG, PNG or WebP image.");
      return;
    }
    if (preview) URL.revokeObjectURL(preview);
    setPreview(URL.createObjectURL(file));
    onImageChange(file);
    setError("");
  }

  function capture() {
    const video = videoRef.current;
    if (!video?.videoWidth) {
      setError("The camera is not ready yet.");
      return;
    }
    const canvas = document.createElement("canvas");
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    canvas.getContext("2d").drawImage(video, 0, 0);
    canvas.toBlob(blob => {
      if (!blob) {
        setError("Unable to capture the image.");
        return;
      }
      setSelected(new File([blob], "support-issue.jpg", { type: "image/jpeg" }));
      stopCamera();
    }, "image/jpeg", 0.9);
  }

  function clearImage() {
    if (preview) URL.revokeObjectURL(preview);
    setPreview("");
    onImageChange(null);
  }

  return (
    <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
      <div className="flex items-center gap-2 font-semibold"><Camera size={18} className="text-indigo-600" />Attach a photo of the issue <span className="text-xs font-normal text-slate-500">(optional)</span></div>
      <p className="mt-1 text-xs text-slate-500">Choose your laptop's integrated camera from the device list. The application prefers a built-in camera and avoids phone/virtual cameras when it can identify them.</p>
      {devices.length > 1 && !preview && <label className="mt-3 block text-sm font-medium">Camera device
        <select value={selectedDeviceId} onChange={event => { setSelectedDeviceId(event.target.value); if (stream) startCamera(event.target.value); }} className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2">
          {devices.map((device, index) => <option key={device.deviceId} value={device.deviceId}>{device.label || `Camera ${index + 1}`}</option>)}
        </select>
      </label>}
      {stream && <div className="mt-3 space-y-2"><video ref={videoRef} autoPlay playsInline muted className="max-h-72 w-full rounded-lg bg-black object-contain" /><div className="flex gap-2"><button type="button" onClick={capture} className="rounded-lg bg-indigo-600 px-3 py-2 text-sm font-semibold text-white">Capture photo</button><button type="button" onClick={stopCamera} className="rounded-lg border bg-white px-3 py-2 text-sm"><CameraOff size={15} className="inline mr-1" />Stop camera</button></div></div>}
      {!stream && <div className="mt-3 flex flex-wrap gap-2"><button type="button" disabled={cameraBusy} onClick={() => startCamera()} className="rounded-lg bg-indigo-600 px-3 py-2 text-sm font-semibold text-white disabled:opacity-60"><Camera size={15} className="mr-1 inline" />{cameraBusy ? "Opening camera..." : "Use camera"}</button><label className="cursor-pointer rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"><ImagePlus size={15} className="mr-1 inline" />Upload image<input type="file" accept="image/jpeg,image/png,image/webp" className="hidden" onChange={e => setSelected(e.target.files?.[0])} /></label></div>}
      {preview && <div className="mt-3 flex flex-wrap items-start gap-3"><img src={preview} alt="Selected issue" className="max-h-36 rounded-lg border object-contain" /><button type="button" onClick={clearImage} className="flex items-center gap-1 rounded-lg border bg-white px-3 py-2 text-sm"><RotateCcw size={14} />Remove image</button></div>}
      {error && <p className="mt-2 text-sm text-red-600">{error}</p>}
    </div>
  );
}
