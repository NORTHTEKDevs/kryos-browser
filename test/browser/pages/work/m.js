import { twice } from "./part.js";
onmessage = e => postMessage("heard " + e.data);
postMessage(twice("m") + " " + (await import("./part.js")).late + " " + typeof importScripts + " " + import.meta.url.split("/").pop());
