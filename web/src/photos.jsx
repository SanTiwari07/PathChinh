import puneWide from "../images/pune-riders.webp";
import puneClose from "../images/pune-riders-phone.webp";
import delhi from "../images/delhi-night.webp";
import pothole from "../images/bengaluru-pothole.webp";
import rig from "../images/rig.webp";
import wiring from "../images/wiring.webp";
import pcb from "../images/pcb.webp";
import wokwi from "../images/wokwi.webp";

const commons = (file) => "https://commons.wikimedia.org/wiki/File:" + file;
const BY = ["CC BY 4.0", "https://creativecommons.org/licenses/by/4.0/"];
const BY_SA = ["CC BY-SA 4.0", "https://creativecommons.org/licenses/by-sa/4.0/"];

export const PHOTOS = {
  pune: {
    src: puneWide, close: puneClose, size: [1800, 962],
    alt: "Two-wheeler riders pass a cement truck on a road with a broken, unsealed surface",
    place: "Shankarsheth Road, Pune, 2024",
    by: "Ganesh Dhamodkar", licence: BY, page: commons("Mix_of_traffic_on_Pune_roads.jpg"), changes: "cropped, number plates blurred",
  },
  delhi: {
    src: delhi, size: [1300, 785],
    alt: "A motorcyclist rides through rain and traffic at night",
    place: "Connaught Place, New Delhi, 2007",
    by: "Vyacheslav Argenberg", licence: BY, page: commons("Delhi,_India,_City_traffic,_Motion.jpg"), changes: "cropped",
  },
  pothole: {
    src: pothole, size: [1100, 656],
    alt: "A pothole filled with muddy water and loose stones in a cracked road",
    place: "Munnekollala, Bengaluru, 2021",
    by: "Gangaasoonu", licence: BY_SA, page: commons("Roads_deformed_T_munnekollala_Bengaluru.jpg"), changes: "cropped",
  },
  rig: { src: rig, size: [680, 510], alt: "Two green circuit boards held apart by wooden posts, carrying an ESP32, motion sensor, GPS, clock and camera" },
  wiring: { src: wiring, size: [640, 470], alt: "Underside of the board, with hand-soldered blue wires" },
  pcb: { src: pcb, size: [1000, 641], alt: "Computer drawing of the PathChinh rider node circuit board" },
  wokwi: { src: wokwi, size: [800, 585], alt: "The ESP32, motion sensor, buzzer and light running in the Wokwi simulator" },
};

export const Credit = ({ photo }) => (
  <>
    Photo: <a href={photo.page}>{photo.by}</a>, <a href={photo.licence[1]}>{photo.licence[0]}</a>, {photo.changes}.
  </>
);

export function Photo({ name, children, className = "" }) {
  const p = PHOTOS[name];
  const image = <img src={p.src} alt={p.alt} width={p.size[0]} height={p.size[1]} />;
  return (
    <figure className={"photo " + className}>
      {p.close ? <picture><source media="(max-width: 1100px)" srcSet={p.close} />{image}</picture> : image}
      <figcaption>
        {children} {p.by && <Credit photo={p} />}
      </figcaption>
    </figure>
  );
}
