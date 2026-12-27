using System;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem.UI;
using UnityEngine.UI;

namespace Revolusyon.Game
{
    /// <summary>Small helpers for building screens in code, all in one style. Works with mouse, keyboard and gamepad.</summary>
    public static class UiKit
    {
        public static readonly Color Ink = new Color(.07f, .07f, .09f), Paper = new Color(.95f, .91f, .82f), Gold = new Color(1f, .72f, .2f), Red = new Color(.80f, .18f, .16f), Blue = new Color(.22f, .36f, .62f);
        static Font _font;
        static Font Font => _font != null ? _font : _font = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");

        public static RectTransform Screen(string name, int order = 0)
        {
            var go = new GameObject(name, typeof(Canvas), typeof(CanvasScaler), typeof(GraphicRaycaster));
            var c = go.GetComponent<Canvas>(); c.renderMode = RenderMode.ScreenSpaceOverlay; c.sortingOrder = order;
            var s = go.GetComponent<CanvasScaler>(); s.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize; s.referenceResolution = new Vector2(1920, 1080); s.matchWidthOrHeight = .5f;
            if (EventSystem.current == null)
            {
                var e = new GameObject("EventSystem", typeof(EventSystem), typeof(InputSystemUIInputModule));
                e.GetComponent<InputSystemUIInputModule>().AssignDefaultActions();
            }
            return (RectTransform)go.transform;
        }

        /// <summary>Places a rectangle. Anchor is 0 to 1 across the parent; position and size are in 1920 x 1080 units.</summary>
        static RectTransform Box(string name, Transform parent, Vector2 anchor, Vector2 pos, Vector2 size)
        {
            var r = (RectTransform)new GameObject(name, typeof(RectTransform)).transform;
            r.SetParent(parent, false); r.anchorMin = r.anchorMax = r.pivot = anchor; r.anchoredPosition = pos; r.sizeDelta = size;
            return r;
        }

        public static Image Panel(string name, Transform parent, Vector2 anchor, Vector2 pos, Vector2 size, Color color)
        {
            var i = Box(name, parent, anchor, pos, size).gameObject.AddComponent<Image>(); i.color = color; i.raycastTarget = false; return i;
        }

        public static Image Fill(string name, Transform parent, Color color)
        {
            var i = Panel(name, parent, Vector2.zero, Vector2.zero, Vector2.zero, color); i.rectTransform.anchorMax = Vector2.one; return i;
        }

        public static Text Label(string text, Transform parent, Vector2 anchor, Vector2 pos, Vector2 size, int fontSize, Color color, TextAnchor align = TextAnchor.MiddleCenter)
        {
            var t = Box("Label", parent, anchor, pos, size).gameObject.AddComponent<Text>();
            t.font = Font; t.text = text; t.fontSize = fontSize; t.fontStyle = FontStyle.Bold; t.color = color; t.alignment = align; t.raycastTarget = false;
            t.horizontalOverflow = HorizontalWrapMode.Overflow; t.verticalOverflow = VerticalWrapMode.Overflow;
            var o = t.gameObject.AddComponent<Outline>(); o.effectColor = Ink; o.effectDistance = new Vector2(3, -3);
            return t;
        }

        public static Button Button(string text, Transform parent, Vector2 anchor, Vector2 pos, Vector2 size, Action click)
        {
            var i = Panel(text, parent, anchor, pos, size, Color.white); i.raycastTarget = true;
            var b = i.gameObject.AddComponent<Button>(); b.targetGraphic = i;
            var c = b.colors; c.normalColor = new Color(.16f, .17f, .21f); c.highlightedColor = c.selectedColor = Red; c.pressedColor = Gold; c.fadeDuration = .05f; b.colors = c;
            Label(text, i.transform, new Vector2(.5f, .5f), Vector2.zero, size, 40, Paper);
            b.onClick.AddListener(() => click());
            return b;
        }

        public static void SetText(Button b, string text) => b.GetComponentInChildren<Text>().text = text;
        public static void Select(Button b) { if (EventSystem.current != null) EventSystem.current.SetSelectedGameObject(b.gameObject); }

        /// <summary>After a mouse click on empty space nothing is selected; bring the selection back so keys keep working.</summary>
        public static void KeepSelection(Button fallback) { if (EventSystem.current != null && EventSystem.current.currentSelectedGameObject == null) Select(fallback); }
    }
}
