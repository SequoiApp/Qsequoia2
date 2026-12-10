from pathlib import Path
import tempfile

from osgeo import gdal
from qgis.core import QgsProject, QgsRasterLayer
from qgis.PyQt import uic
from qgis.PyQt.QtWidgets import QDialog
from qgis.PyQt.QtWidgets import QDialog, QFileDialog

from qsequoia2.modules.utils.Qmessage import messageBar
from qsequoia2.modules.utils.variable import get_project_variable

FORM_CLASS, _ = uic.loadUiType(str(Path(__file__).parent / "pdf_to_mbtiles.ui"))


def pdf_to_mbtiles(pdf : Path, output : Path, src_crs="EPSG:2154", min_zoom=12, max_zoom=19,add_to_project=False) -> Path:
    """Convertit un PDF géoréférencé en MBTiles (EPSG:3857)."""
    with gdal.ExceptionMgr(), tempfile.TemporaryDirectory() as tmp:
        warped = str(Path(tmp) / "warped.tif")
        gdal.Warp(warped, str(pdf), srcSRS=src_crs, dstSRS="EPSG:3857", resampleAlg="lanczos")
        gdal.Translate(str(output), warped, format="MBTILES", creationOptions=[
            "TILE_FORMAT=PNG", f"MINZOOM={min_zoom}", f"MAXZOOM={max_zoom}", "QUALITY=100"])
        ds = gdal.Open(str(output), gdal.GA_Update)
        ds.BuildOverviews("LANCZOS", [2, 4, 8, 16, 32])
        ds = None

    if add_to_project:
        QgsProject.instance().addMapLayer(QgsRasterLayer(str(output), output.stem))
    return output


class ConvertToMBtiles(QDialog, FORM_CLASS):
    """Interface : lit les champs puis appelle pdf_to_mbtiles()."""

    def __init__(self, iface, parent=None):
        super().__init__(parent)
        self.iface = iface
        self.setupUi(self)
        self.buttonBox.accepted.connect(self.convert)
        self.btn_input_path.clicked.connect(self.select_pdf)
        self.btn_output_path.clicked.connect(self.select_output)

    def convert(self):
        pdf, output = self.le_input_path.text().strip(), self.le_output_path.text().strip()
        if not pdf or not output:
            messageBar(self.iface, "Choisissez d’abord un PDF et un fichier de sortie.", "w")
        try:
            result = pdf_to_mbtiles(
                Path(pdf), Path(output),
                min_zoom=int(self.spinBox_zoom_min.value() or 12),
                max_zoom=int(self.spinBox_zoom_max.value() or 19),
                add_to_project=self.cb_add_map_layer.isChecked())
        except (RuntimeError, ValueError) as error:
            messageBar(self.iface, f"Échec de la conversion : {error}", "c")
            return
        messageBar(self.iface, f"MBTiles prêt pour Guru Maps : {result}", "s", 10)


    def select_pdf(self):
        base_path = QgsProject.instance().homePath() or str(Path.home())
        file, _ = QFileDialog.getOpenFileName(self, "Sélectionner un PDF", base_path, "PDF (*.pdf)")
        if file:
            self.le_input_path.setText(file)

    def select_output(self):
        default = str(Path(self.le_input_path.text()).with_suffix(".mbtiles")) if self.le_input_path.text() else ""
        file, _ = QFileDialog.getSaveFileName(self, "Enregistrer le MBTiles", default, "MBTiles (*.mbtiles)")
        if file:
            self.le_output_path.setText(file)
