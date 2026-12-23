using System;
using System.Collections;
using UnityEngine;

namespace FrameWork.UI
{
    public abstract class ViewBase : MonoBehaviour
    {
        protected enum AnimationMode
        {
            None,
            Scale,
            MoveUp
        }

        [SerializeField] protected AnimationMode animType;
        private RectTransform content;
        private Vector3 restingScale;
        private Vector2 restingPosition;
        private Coroutine animationRoutine;

        protected virtual void OnEnable()
        {
            if (animType == AnimationMode.None)
                return;

            content = transform.Find("content") as RectTransform;
            if (content == null)
            {
                Debug.LogError("弹窗动画需要名为 content 的直接子 RectTransform。", this);
                return;
            }

            restingScale = content.localScale;
            restingPosition = content.anchoredPosition;
            SetPose(0f);
            animationRoutine = StartCoroutine(Animate(true, null));
        }

        public void CloseAnim(Action onComplete)
        {
            if (animationRoutine != null)
                StopCoroutine(animationRoutine);

            if (animType == AnimationMode.None || !isActiveAndEnabled || content == null)
            {
                onComplete?.Invoke();
                return;
            }

            animationRoutine = StartCoroutine(Animate(false, onComplete));
        }

        protected virtual void OnDisable()
        {
            if (animationRoutine != null)
                StopCoroutine(animationRoutine);
            animationRoutine = null;
            if (content != null)
                SetPose(1f);
            content = null;
        }

        private IEnumerator Animate(bool opening, Action onComplete)
        {
            float start = opening ? 0f : CurrentPose();
            float peak = 1.2f;
            float firstDuration = opening ? .2f : .1f;
            float elapsed = 0f;
            while (elapsed < .3f)
            {
                float pose = elapsed < firstDuration
                    ? Mathf.SmoothStep(start, peak, elapsed / firstDuration)
                    : Mathf.SmoothStep(peak, opening ? 1f : 0f, (elapsed - firstDuration) / (.3f - firstDuration));
                SetPose(pose);
                yield return null;
                elapsed += Time.unscaledDeltaTime;
            }

            SetPose(opening ? 1f : 0f);
            animationRoutine = null;
            onComplete?.Invoke();
        }

        private float Travel => Mathf.Max(1f, ((RectTransform)content.parent).rect.height * .5f);

        private float CurrentPose()
        {
            if (animType == AnimationMode.MoveUp)
                return 1f + (content.anchoredPosition.y - restingPosition.y) / Travel;
            return restingScale.x == 0f ? 1f : content.localScale.x / restingScale.x;
        }

        private void SetPose(float pose)
        {
            if (animType == AnimationMode.Scale)
                content.localScale = restingScale * pose;
            else if (animType == AnimationMode.MoveUp)
                content.anchoredPosition = restingPosition + Vector2.up * ((pose - 1f) * Travel);
        }
    }
}
