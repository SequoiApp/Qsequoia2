from pathlib import Path
import sqlite3

from qgis.core import (
    QgsApplication, QgsEditorWidgetSetup, QgsExpression, QgsFeatureRequest, QgsProject,
    QgsVariantUtils, QgsVectorLayer, QgsVectorLayerUtils,
)
from qgis.gui import QgsAttributeDialog, QgsAttributeEditorContext
from qgis.PyQt import uic
from qgis.PyQt.QtCore import QTimer
from qgis.PyQt.QtWidgets import QMessageBox, QWidget

from qsequoia2.modules.utils.database.database_manager import Qsequoia2DbManager
from qsequoia2.modules.utils.database.database_entities import Qsequoia2DbEntities
from qsequoia2.modules.utils.Qmessage import messageBar
from qsequoia2.modules.utils.seq_config import (
    _find_existing_seq_layer, resolve_seq_layer, seq_field,
)
from qsequoia2.modules.utils.variable import get_project_variable

module_dir = Path(__file__).parent
form_class, _ = uic.loadUiType(str(module_dir / "engagement_fiscaux.ui"))

PARCA_IDU_FIELD = seq_field("idu")["name"]
PARCA_KEY = "v.seq.parca.poly"
ENGAGEMENT_TABLE = "engagement_fiscal"
ENGAGEMENT_PARCA_TABLE = "engagement_fiscal_parca"


class EngagementDialog(QWidget, form_class):
    def __init__(self, iface, parent=None):
        super().__init__(parent)
        self.setupUi(self)
        self.iface = iface
        self.project = QgsProject.instance()
        self.parca_layer = None
        self.engagement_layer = None
        self.dbm = None
        self.dbe = None

        icon = QgsApplication.getThemeIcon
        self.lbl_parca_warning.setPixmap(icon("/mIconWarning.svg").pixmap(16, 16))
        self.btn_select_parca.setIcon(icon("/mActionSelectAll.svg"))
        self.btn_add_engagement.setIcon(icon("/mActionAdd.svg"))
        self.btn_edit_engagement.setIcon(icon("/mActionToggleEditing.svg"))
        self.btn_delete_engagement.setIcon(icon("/mActionRemove.svg"))

        self.cb_engagement.activated.connect(self.refresh_parca_summary)
        self.btn_add_engagement.clicked.connect(self.add_engagement)
        self.btn_edit_engagement.clicked.connect(self.edit_engagement)
        self.btn_delete_engagement.clicked.connect(self.delete_engagement)
        self.btn_select_parca.clicked.connect(self.select_parca)
        self.btn_link_parca.clicked.connect(self.link_parca)
        self.btn_unlink_parca.clicked.connect(self.unlink_parca)

        self.project.layersAdded.connect(self._on_layers_changed)
        self.project.layersRemoved.connect(self._on_layers_changed)

        self.load_layers()

    def _on_layers_changed(self):
        QTimer.singleShot(0, self.load_layers)

    def load_layers(self):
        seq_id = get_project_variable("QS2_seq_id")
        self.parca_layer = resolve_seq_layer("parca", self.project, seq_id=seq_id, spatial_only=True)

        has_parca_layer = self.parca_layer is not None
        if has_parca_layer:
            if self.dbm is None:
                self.dbm = Qsequoia2DbManager(PARCA_KEY)
            if self.dbe is None:
                self.dbe = Qsequoia2DbEntities(self.dbm)
            self.load_or_create_engagement()
        else:
            if self.dbm is not None:
                self.dbm.close()
            self.dbm = None
            self.dbe = None
            self.engagement_layer = None

        self.refresh_ui()

    def load_or_create_engagement(self):
        """Réutilise la couche engagement ou crée et charge la table manquante."""
        self.engagement_layer = _find_existing_seq_layer(self.dbm.db_path, "table", layername=ENGAGEMENT_TABLE)
        if self.engagement_layer is not None:
            return

        if not self.dbe.get_columns(ENGAGEMENT_TABLE):
            if not self.dbm.ddl_execute(module_dir / "engagement.sql"):
                messageBar(self.iface, "Impossible de créer les tables des engagements.", "c")
                return

        engagement_uri = f"{self.dbm.db_path.as_posix()}|layername={ENGAGEMENT_TABLE}"
        self.engagement_layer = QgsVectorLayer(engagement_uri, ENGAGEMENT_TABLE, "ogr")
        self.project.addMapLayer(self.engagement_layer)

    def refresh_ui(self):
        has_parca_layer = self.parca_layer is not None
        self.parca_hint.setVisible(not has_parca_layer)
        for widget in (self.grp_engagement, self.btn_link_parca, self.btn_unlink_parca):
            widget.setEnabled(has_parca_layer)

        engagement_combo = self.cb_engagement
        selected_engagement_fid = engagement_combo.currentData()
        engagement_combo.clear()

        if self.engagement_layer is not None:
            for engagement_feature in self.engagement_layer.getFeatures():
                engagement_combo.addItem(
                    f'{engagement_feature["nom"]} ({engagement_feature["type"]})', engagement_feature.id(),
                )

        engagement_combo.setCurrentIndex(max(0, engagement_combo.findData(selected_engagement_fid)))
        engagement_combo.setEnabled(engagement_combo.count() > 0)

        self.refresh_parca_summary()

    def refresh_parca_summary(self):
        engagement_fid = self.cb_engagement.currentData()
        if engagement_fid is None:
            parca_count, parca_area_text = "-", "-"
        else:
            parca_count, parca_hectares, _ = self.parca_summary(engagement_fid)
            parca_area_text = "Indisponible" if parca_hectares is None else f"{parca_hectares:.2f} ha"

        self.lbl_parca_count.setText(str(parca_count))
        self.lbl_parca_area.setText(parca_area_text)

    def select_parca(self):
        _, _, parca_fids = self.parca_summary(self.cb_engagement.currentData())
        self.parca_layer.selectByIds(list(parca_fids))

    def parca_summary(self, engagement_fid):
        """Nombre, surface (ha, None si incomplète) et fid QGIS des parca liées."""
        engagement_parca_rows = self.dbe.request(
            ENGAGEMENT_PARCA_TABLE, "engagement_fiscal_fid", engagement_fid, fetchone=False,
        ) or []
        if not engagement_parca_rows:
            return 0, 0.0, set()

        parca_idu_values = ", ".join(
            QgsExpression.quotedString(engagement_parca_row["parca_idu"])
            for engagement_parca_row in engagement_parca_rows
        )
        parca_request = QgsFeatureRequest().setFilterExpression(f'"{PARCA_IDU_FIELD}" IN ({parca_idu_values})')
        parca_area_field = seq_field("cad_area")["name"]

        parca_fids, parca_areas = set(), []
        for parca_feature in self.parca_layer.getFeatures(parca_request):
            parca_fids.add(parca_feature.id())
            parca_area = parca_feature[parca_area_field]
            parca_areas.append(None if QgsVariantUtils.isNull(parca_area) else float(parca_area))
        return len(parca_fids), (None if None in parca_areas else sum(parca_areas)), parca_fids

    def _edit_form(self, engagement_feature, mode):
        engagement_layer = self.engagement_layer
        owns_edit_session = not engagement_layer.isEditable()
        if owns_edit_session and not engagement_layer.startEditing():
            messageBar(self.iface, "Impossible de modifier la table des engagements.", "c")
            return
        engagement_layer.setEditorWidgetSetup(
            engagement_layer.fields().indexOf("fid"), QgsEditorWidgetSetup("Hidden", {}),
        )
        engagement_form = QgsAttributeDialog(engagement_layer, engagement_feature, False, self)

        engagement_form.setMode(mode)
        accepted = engagement_form.exec()
        engagement_form.deleteLater()
        if owns_edit_session:
            if not accepted:
                engagement_layer.rollBack()
            elif not engagement_layer.commitChanges():
                messageBar(self.iface, "\n".join(engagement_layer.commitErrors()), "c")
                engagement_layer.rollBack()

        if accepted:
            self.refresh_ui()

    def add_engagement(self):
        if self.engagement_layer:
            self._edit_form(
                QgsVectorLayerUtils.createFeature(self.engagement_layer),
                QgsAttributeEditorContext.AddFeatureMode
            )

    def edit_engagement(self):
        self._edit_form(
            self.engagement_layer.getFeature(self.cb_engagement.currentData()),
            QgsAttributeEditorContext.SingleEditMode
        )

    def delete_engagement(self):
        engagement_fid = self.cb_engagement.currentData()
        engagement_name = self.cb_engagement.currentText()
        buttons = QMessageBox.StandardButton
        if QMessageBox.question(self, "Supprimer l’engagement",
                                f"Supprimer l’engagement {engagement_name} et ses liens avec les parca ?",
                                buttons.Yes | buttons.No, buttons.No) != buttons.Yes:
            return
        if self.engagement_layer.isEditable():
            engagement_layer = self.engagement_layer
            engagement_layer.beginEditCommand("Supprimer un engagement")
            if not engagement_layer.deleteFeature(engagement_fid):
                engagement_layer.destroyEditCommand()
                messageBar(self.iface, "Impossible de supprimer l’engagement.", "c")
                return
            engagement_layer.endEditCommand()
            self.refresh_ui()
            return
        try:
            self.dbe.delete(ENGAGEMENT_TABLE, ("fid",), (engagement_fid,))
        except sqlite3.Error as error:
            messageBar(self.iface, str(error), "c")
            return

        self.engagement_layer.reload()
        self.refresh_ui()
        messageBar(self.iface, f"L’engagement {engagement_name} a été supprimé.", "s")

    def _selected_parca_idus(self):
        return [
            parca_feature[PARCA_IDU_FIELD] for parca_feature in self.parca_layer.getSelectedFeatures()
            if not QgsVariantUtils.isNull(parca_feature[PARCA_IDU_FIELD])
        ]

    def _report_parca_links(self, parca_link_summary):
        self.refresh_parca_summary()
        messageBar(self.iface, f"{self.cb_engagement.currentText()} — {parca_link_summary}.", "s")

    def link_parca(self):
        engagement_fid = self.cb_engagement.currentData()
        parca_idus = self._selected_parca_idus()
        linked_parca_count = 0
        for parca_idu in parca_idus:
            try:
                self.dbe.insert(
                    ENGAGEMENT_PARCA_TABLE, ("engagement_fiscal_fid", "parca_idu"), (engagement_fid, parca_idu),
                )
                linked_parca_count += 1
            except sqlite3.IntegrityError:
                pass  # couple déjà présent (UNIQUE)
        self._report_parca_links(
            f"parca liées : {linked_parca_count}, déjà liées : {len(parca_idus) - linked_parca_count}",
        )

    def unlink_parca(self):
        engagement_fid = self.cb_engagement.currentData()
        unlinked_parca_count = sum(
            self.dbe.delete(
                ENGAGEMENT_PARCA_TABLE, ("engagement_fiscal_fid", "parca_idu"), (engagement_fid, parca_idu),
            )
            for parca_idu in self._selected_parca_idus()
        )
        self._report_parca_links(f"parca déliées : {unlinked_parca_count}")
